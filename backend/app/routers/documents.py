"""
Documents Router

Manage uploaded documents - list, get details, delete.
"""

from fastapi import APIRouter, HTTPException
import shutil

from app.models.schemas import DocumentMetadata, DocumentListResponse
from app.routers.upload import get_pipeline
from app.config import get_settings

router = APIRouter()


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents():
    """
    List all uploaded documents.
    
    Returns document metadata including processing status
    and chunk counts.
    """
    pipeline = get_pipeline()
    if not pipeline:
        return DocumentListResponse(documents=[], total=0)
    
    documents = pipeline.list_documents()
    
    return DocumentListResponse(
        documents=documents,
        total=len(documents),
    )


@router.get("/documents/{document_id}", response_model=DocumentMetadata)
async def get_document(document_id: str):
    """
    Get details for a specific document.
    
    Args:
        document_id: Unique document identifier
        
    Returns:
        Document metadata
    """
    pipeline = get_pipeline()
    if not pipeline:
        raise HTTPException(status_code=503, detail="System not ready")
    
    document = pipeline.get_document(document_id)
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """
    Delete a document and its embeddings.
    
    Removes the document from the vector store and
    deletes the uploaded file.
    
    Args:
        document_id: Document to delete
        
    Returns:
        Success message
    """
    pipeline = get_pipeline()
    if not pipeline:
        raise HTTPException(status_code=503, detail="System not ready")
    
    # Get document before deletion
    document = pipeline.get_document(document_id)
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Delete from pipeline (vector store + metadata)
    success = pipeline.delete_document(document_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete document")
    
    # Delete uploaded file
    settings = get_settings()
    upload_path = settings.upload_path / document_id
    
    if upload_path.exists():
        shutil.rmtree(upload_path)
    
    return {
        "success": True,
        "message": f"Document '{document.filename}' deleted successfully",
    }


@router.get("/documents/{document_id}/chunks")
async def get_document_chunks(document_id: str):
    """
    Get all chunks for a document.
    
    Useful for debugging and understanding how
    the document was processed.
    
    Args:
        document_id: Document ID
        
    Returns:
        List of chunks with metadata
    """
    pipeline = get_pipeline()
    if not pipeline:
        raise HTTPException(status_code=503, detail="System not ready")
    
    document = pipeline.get_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get chunks from vector store
    chunks = pipeline.vector_store.get_document_chunks(document_id)
    
    return {
        "document_id": document_id,
        "filename": document.filename,
        "total_chunks": len(chunks),
        "chunks": chunks,
    }
