"""
Retriever Module

Handles semantic retrieval from the vector store.
Supports multimodal queries and result reranking.
"""

from typing import Optional
import numpy as np

from app.rag.vector_store import VectorStore
from app.services.embedding_service import EmbeddingService
from app.models.schemas import Citation


class Retriever:
    """
    Semantic retriever for the RAG pipeline.
    
    Converts queries to embeddings and searches the vector store
    for relevant document chunks.
    """
    
    def __init__(
        self,
        vector_store: VectorStore,
        embedding_service: EmbeddingService,
        top_k: int = 5,
        similarity_threshold: float = 0.3,
    ):
        """
        Initialize retriever.
        
        Args:
            vector_store: FAISS vector store instance
            embedding_service: Service for generating embeddings
            top_k: Default number of results
            similarity_threshold: Minimum score for results
        """
        self.vector_store = vector_store
        self.embedding_service = embedding_service
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold
    
    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        document_ids: Optional[list[str]] = None,
    ) -> list[tuple[dict, float]]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: User's question
            top_k: Number of results (default: self.top_k)
            document_ids: Optional filter by documents
            
        Returns:
            List of (metadata, score) tuples sorted by relevance
        """
        top_k = top_k or self.top_k
        
        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(query)
        
        # Search vector store
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            document_ids=document_ids,
            threshold=self.similarity_threshold,
        )
        
        # Results are already sorted by score
        return results
    
    def retrieve_with_reranking(
        self,
        query: str,
        top_k: int = 5,
        initial_k: int = 20,
        document_ids: Optional[list[str]] = None,
    ) -> list[tuple[dict, float]]:
        """
        Retrieve with expanded search and reranking.
        
        First retrieves more candidates, then reranks them
        for better precision.
        
        Args:
            query: User's question
            top_k: Final number of results
            initial_k: Initial retrieval count
            document_ids: Optional document filter
            
        Returns:
            Reranked list of (metadata, score) tuples
        """
        # Get initial candidates
        candidates = self.retrieve(
            query=query,
            top_k=initial_k,
            document_ids=document_ids,
        )
        
        if not candidates:
            return []
        
        # Simple reranking based on query term overlap
        query_terms = set(query.lower().split())
        
        reranked = []
        for metadata, semantic_score in candidates:
            chunk_text = metadata.get("text", "").lower()
            chunk_terms = set(chunk_text.split())
            
            # Calculate term overlap bonus
            overlap = len(query_terms & chunk_terms)
            overlap_bonus = overlap * 0.05  # Small bonus per matching term
            
            # Combined score
            final_score = semantic_score + overlap_bonus
            reranked.append((metadata, final_score))
        
        # Sort by final score
        reranked.sort(key=lambda x: x[1], reverse=True)
        
        return reranked[:top_k]
    
    def to_citations(
        self,
        results: list[tuple[dict, float]],
    ) -> list[Citation]:
        """
        Convert retrieval results to Citation objects.
        
        Args:
            results: List of (metadata, score) tuples
            
        Returns:
            List of Citation objects
        """
        citations = []
        
        for metadata, score in results:
            if metadata.get("deleted"):
                continue
                
            citation = Citation(
                document_id=metadata.get("document_id", ""),
                document_name=metadata.get("document_name", "Unknown"),
                page_number=metadata.get("page_number", 1),
                chunk_text=metadata.get("text", "")[:500],  # Limit text length
                relevance_score=min(score, 1.0),  # Cap at 1.0
            )
            citations.append(citation)
        
        return citations
    
    def get_context_text(
        self,
        results: list[tuple[dict, float]],
        max_length: int = 4000,
    ) -> str:
        """
        Build context string from retrieved chunks.
        
        Args:
            results: Retrieval results
            max_length: Maximum context length
            
        Returns:
            Formatted context string for LLM
        """
        context_parts = []
        current_length = 0
        
        for i, (metadata, score) in enumerate(results):
            if metadata.get("deleted"):
                continue
            
            text = metadata.get("text", "")
            doc_name = metadata.get("document_name", "Unknown")
            page = metadata.get("page_number", 1)
            
            # Format chunk with source info
            chunk_header = f"[Source: {doc_name}, Page {page}]"
            chunk_text = f"{chunk_header}\n{text}"
            
            # Check length
            if current_length + len(chunk_text) > max_length:
                # Truncate if needed
                remaining = max_length - current_length
                if remaining > 100:  # Only add if meaningful
                    chunk_text = chunk_text[:remaining] + "..."
                    context_parts.append(chunk_text)
                break
            
            context_parts.append(chunk_text)
            current_length += len(chunk_text) + 2  # +2 for separator
        
        return "\n\n".join(context_parts)
