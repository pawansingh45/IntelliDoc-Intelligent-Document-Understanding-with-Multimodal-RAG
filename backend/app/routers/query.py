"""
Query Router

Handles question answering and chat interactions.
Provides both single-query and conversational endpoints.
"""

from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
import json

from app.models.schemas import (
    QueryRequest,
    QueryResponse,
    ChatRequest,
    ChatResponse,
    ChatMessage,
)
from app.routers.upload import get_pipeline

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Answer a single question using RAG.
    
    Searches all documents (or specified ones) and generates
    an answer with source citations.
    
    Args:
        request: Query with question and optional document filter
        
    Returns:
        Answer with citations and confidence score
    """
    pipeline = get_pipeline()
    if not pipeline:
        raise HTTPException(
            status_code=503,
            detail="System not ready. Please wait for models to load.",
        )
    
    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty",
        )
    
    try:
        response = await pipeline.query(
            question=request.question,
            document_ids=request.document_ids,
            top_k=request.top_k,
        )
        return response
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}",
        )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Conversational chat with document understanding.
    
    Maintains conversation history for follow-up questions.
    Pass the returned conversation_id in subsequent requests
    to continue the conversation.
    
    Args:
        request: Chat message with optional conversation ID
        
    Returns:
        Response with conversation ID and citations
    """
    pipeline = get_pipeline()
    if not pipeline:
        raise HTTPException(
            status_code=503,
            detail="System not ready. Please wait for models to load.",
        )
    
    if not request.message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty",
        )
    
    try:
        conversation_id, response_message, citations = await pipeline.chat(
            message=request.message,
            conversation_id=request.conversation_id,
            document_ids=request.document_ids,
        )
        
        return ChatResponse(
            conversation_id=conversation_id,
            message=response_message,
            citations=citations,
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing chat: {str(e)}",
        )


@router.post("/query/stream")
async def query_documents_stream(request: QueryRequest):
    """
    Answer a question with streaming response.
    
    Returns a Server-Sent Events (SSE) stream with:
    - Incremental answer tokens
    - Final citations
    
    Use this for a better UX with long responses.
    """
    pipeline = get_pipeline()
    if not pipeline:
        raise HTTPException(
            status_code=503,
            detail="System not ready. Please wait for models to load.",
        )
    
    async def generate_stream():
        try:
            # First, retrieve relevant documents
            results = pipeline.retriever.retrieve_with_reranking(
                query=request.question,
                top_k=request.top_k or 5,
                document_ids=request.document_ids,
            )
            
            if not results:
                yield f"data: {json.dumps({'type': 'token', 'content': 'No relevant information found.'})}\n\n"
                yield f"data: {json.dumps({'type': 'done', 'citations': []})}\n\n"
                return
            
            # Build context
            context = pipeline.retriever.get_context_text(results)
            
            # Stream the answer
            for token in pipeline.generator.generate_streaming(
                query=request.question,
                context=context,
            ):
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
            
            # Send citations at the end
            citations = [
                {
                    "document_id": m.get("document_id"),
                    "document_name": m.get("document_name"),
                    "page_number": m.get("page_number"),
                    "chunk_text": m.get("text", "")[:200],
                    "relevance_score": s,
                }
                for m, s in results
            ]
            
            yield f"data: {json.dumps({'type': 'done', 'citations': citations})}\n\n"
            
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
