"""
RAG Pipeline

Orchestrates the full Retrieval-Augmented Generation workflow:
Document → Embedding → Storage → Retrieval → Generation

This is the main entry point for document processing and Q&A.
"""

import uuid
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field

from app.config import get_settings
from app.services.document_processor import DocumentProcessor, ExtractedDocument
from app.services.ocr_service import OCRService
from app.services.chunking_service import ChunkingService, Chunk
from app.services.embedding_service import EmbeddingService
from app.rag.vector_store import VectorStore
from app.rag.retriever import Retriever
from app.rag.generator import LLMGenerator
from app.models.schemas import (
    DocumentMetadata, 
    QueryResponse, 
    Citation,
    ChatMessage,
)


@dataclass 
class ConversationMemory:
    """Stores conversation history for multi-turn interactions."""
    conversation_id: str
    messages: list[dict] = field(default_factory=list)
    document_ids: list[str] = field(default_factory=list)
    
    def add_message(self, role: str, content: str):
        self.messages.append({"role": role, "content": content})
        # Keep last 10 messages to avoid context overflow
        if len(self.messages) > 10:
            self.messages = self.messages[-10:]


class RAGPipeline:
    """
    Complete RAG pipeline for document understanding.
    
    Handles:
    - Document ingestion and processing
    - Embedding generation and storage
    - Query processing and retrieval
    - Answer generation with citations
    - Conversation memory for follow-ups
    """
    
    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store: VectorStore,
    ):
        """
        Initialize the RAG pipeline.
        
        Args:
            embedding_service: Pre-loaded embedding service
            vector_store: Pre-initialized vector store
        """
        settings = get_settings()
        
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        
        # Initialize components
        self.document_processor = DocumentProcessor(
            tesseract_path=settings.tesseract_path
        )
        self.ocr_service = OCRService(
            tesseract_path=settings.tesseract_path
        )
        self.chunking_service = ChunkingService(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        self.retriever = Retriever(
            vector_store=vector_store,
            embedding_service=embedding_service,
            top_k=settings.top_k_results,
            similarity_threshold=settings.similarity_threshold,
        )
        
        # LLM generator (lazy loaded to save memory)
        self._generator: Optional[LLMGenerator] = None
        
        # Conversation memory
        self.conversations: dict[str, ConversationMemory] = {}
        
        # Document metadata store
        self.documents: dict[str, DocumentMetadata] = {}
    
    @property
    def generator(self) -> LLMGenerator:
        """Lazy-load the LLM generator."""
        if self._generator is None:
            settings = get_settings()
            self._generator = LLMGenerator(model_name=settings.llm_model)
        return self._generator
    
    async def ingest_document(
        self,
        file_path: Path,
        document_id: str,
        file_type: str,
        filename: str,
    ) -> DocumentMetadata:
        """
        Process and ingest a document into the system.
        
        Args:
            file_path: Path to uploaded file
            document_id: Unique document identifier
            file_type: Type of file (pdf, docx, image)
            filename: Original filename
            
        Returns:
            DocumentMetadata with processing results
        """
        # Extract content from document
        extracted = await self.document_processor.process_document(
            file_path=file_path,
            document_id=document_id,
            file_type=file_type,
        )
        
        # Apply OCR to images if needed
        await self._apply_ocr(extracted)
        
        # Create chunks from all pages
        all_chunks = []
        for page in extracted.pages:
            if page.text:
                chunks = self.chunking_service.chunk_text(
                    text=page.text,
                    document_id=document_id,
                    document_name=filename,
                    page_number=page.page_number,
                    start_index=len(all_chunks),
                )
                all_chunks.extend(chunks)
        
        # Generate embeddings for all chunks
        if all_chunks:
            chunk_texts = [chunk.text for chunk in all_chunks]
            embeddings = self.embedding_service.embed_text(chunk_texts)
            
            # Store in vector store
            self.vector_store.add(embeddings=embeddings, chunks=all_chunks)
            
            # Save index
            self.vector_store.save()
        
        # Create and store metadata
        file_size = file_path.stat().st_size if file_path.exists() else 0
        
        metadata = DocumentMetadata(
            id=document_id,
            filename=filename,
            file_type=file_type,
            file_size=file_size,
            page_count=extracted.total_pages,
            processed=True,
            chunk_count=len(all_chunks),
        )
        
        self.documents[document_id] = metadata
        
        return metadata
    
    async def _apply_ocr(self, extracted: ExtractedDocument):
        """Apply OCR to pages with images but no text."""
        for page in extracted.pages:
            # If page has images but no text, run OCR
            if page.images and not page.text.strip():
                texts = []
                for img in page.images:
                    text = self.ocr_service.extract_text(img)
                    if text:
                        texts.append(text)
                page.text = "\n\n".join(texts)
    
    async def query(
        self,
        question: str,
        document_ids: Optional[list[str]] = None,
        top_k: int = 5,
    ) -> QueryResponse:
        """
        Answer a question using RAG.
        
        Args:
            question: User's question
            document_ids: Optional filter by documents
            top_k: Number of chunks to retrieve
            
        Returns:
            QueryResponse with answer and citations
        """
        # Retrieve relevant chunks
        results = self.retriever.retrieve_with_reranking(
            query=question,
            top_k=top_k,
            document_ids=document_ids,
        )
        
        if not results:
            return QueryResponse(
                answer="I couldn't find any relevant information in the uploaded documents to answer your question.",
                citations=[],
                confidence=0.0,
            )
        
        # Build context from results
        context = self.retriever.get_context_text(results)
        
        # Generate answer
        answer = self.generator.generate(
            query=question,
            context=context,
        )
        
        # Create citations
        citations = self.retriever.to_citations(results)
        
        # Calculate confidence
        confidence = self.generator.compute_confidence(answer, context)
        
        return QueryResponse(
            answer=answer,
            citations=citations,
            confidence=confidence,
        )
    
    async def chat(
        self,
        message: str,
        conversation_id: Optional[str] = None,
        document_ids: Optional[list[str]] = None,
    ) -> tuple[str, ChatMessage, list[Citation]]:
        """
        Handle a chat message with conversation memory.
        
        Args:
            message: User's message
            conversation_id: Existing conversation ID or None for new
            document_ids: Optional document filter
            
        Returns:
            Tuple of (conversation_id, response_message, citations)
        """
        # Get or create conversation
        if conversation_id and conversation_id in self.conversations:
            conversation = self.conversations[conversation_id]
        else:
            conversation_id = str(uuid.uuid4())
            conversation = ConversationMemory(
                conversation_id=conversation_id,
                document_ids=document_ids or [],
            )
            self.conversations[conversation_id] = conversation
        
        # Add user message to history
        conversation.add_message("user", message)
        
        # Use conversation's document filter if not specified
        docs_to_search = document_ids or conversation.document_ids or None
        
        # Retrieve with context from conversation
        results = self.retriever.retrieve_with_reranking(
            query=message,
            top_k=5,
            document_ids=docs_to_search,
        )
        
        # Build context
        context = self.retriever.get_context_text(results) if results else ""
        
        # Generate response with conversation history
        if context:
            answer = self.generator.generate(
                query=message,
                context=context,
                conversation_history=conversation.messages[:-1],  # Exclude current
            )
        else:
            answer = "I don't have enough information from the documents to answer that question. Could you upload relevant documents first?"
        
        # Add assistant response to history
        conversation.add_message("assistant", answer)
        
        # Create response message
        citations = self.retriever.to_citations(results) if results else []
        
        response_message = ChatMessage(
            role="assistant",
            content=answer,
            citations=citations,
        )
        
        return conversation_id, response_message, citations
    
    def get_document(self, document_id: str) -> Optional[DocumentMetadata]:
        """Get document metadata by ID."""
        return self.documents.get(document_id)
    
    def list_documents(self) -> list[DocumentMetadata]:
        """List all documents."""
        return list(self.documents.values())
    
    def delete_document(self, document_id: str) -> bool:
        """Remove a document from the system."""
        if document_id in self.documents:
            # Remove from vector store
            self.vector_store.delete_document(document_id)
            self.vector_store.save()
            
            # Remove metadata
            del self.documents[document_id]
            
            return True
        return False
