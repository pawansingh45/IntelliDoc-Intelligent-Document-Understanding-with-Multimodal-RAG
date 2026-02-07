"""
Document Upload Router

Handles document upload, processing, and status tracking.
Supports PDF, DOCX, and image files.
"""

import shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, BackgroundTasks

from app.config import get_settings
from app.models.schemas import DocumentResponse, DocumentMetadata, ProcessingStatus
from app.utils.file_utils import (
    generate_document_id,
    get_file_type,
    is_supported_file,
    get_safe_filename,
)
from app.dependencies import get_embedding_service, get_vector_store
from app.rag.pipeline import RAGPipeline

router = APIRouter()

# Track processing status
processing_status: dict[str, ProcessingStatus] = {}

# Global pipeline instance
_pipeline: RAGPipeline = None


def get_pipeline() -> RAGPipeline:
    """Get or create the RAG pipeline instance."""
    global _pipeline
    if _pipeline is None:
        embedding_service = get_embedding_service()
        vector_store = get_vector_store()
        if embedding_service and vector_store:
            _pipeline = RAGPipeline(
                embedding_service=embedding_service,
                vector_store=vector_store,
            )
    return _pipeline


async def process_document_background(
    file_path: Path,
    document_id: str,
    file_type: str,
    filename: str,
):
    """Background task for document processing."""
    try:
        # Update status
        processing_status[document_id] = ProcessingStatus(
            document_id=document_id,
            status="processing",
            progress=10,
            message="Extracting content...",
        )
        
        pipeline = get_pipeline()
        if not pipeline:
            raise RuntimeError("Pipeline not initialized")
        
        # Process the document
        processing_status[document_id].progress = 30
        processing_status[document_id].message = "Processing document..."
        
        metadata = await pipeline.ingest_document(
            file_path=file_path,
            document_id=document_id,
            file_type=file_type,
            filename=filename,
        )
        
        processing_status[document_id] = ProcessingStatus(
            document_id=document_id,
            status="completed",
            progress=100,
            message=f"Successfully processed {metadata.chunk_count} chunks",
        )
        
    except Exception as e:
        processing_status[document_id] = ProcessingStatus(
            document_id=document_id,
            status="failed",
            progress=0,
            message=str(e),
        )


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """
    Upload a document for processing.
    
    Accepts PDF, DOCX, and image files (PNG, JPG, TIFF).
    Processing happens in the background.
    
    Returns:
        DocumentResponse with document ID and initial status
    """
    settings = get_settings()
    
    # Validate file type
    if not is_supported_file(file.filename, file.content_type):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported: PDF, DOCX, PNG, JPG, TIFF",
        )
    
    # Check file size
    contents = await file.read()
    file_size = len(contents)
    
    if file_size > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {settings.max_file_size_mb}MB",
        )
    
    # Generate document ID and safe filename
    document_id = generate_document_id()
    safe_filename = get_safe_filename(file.filename)
    file_type = get_file_type(file.filename, file.content_type)
    
    # Save file to upload directory
    upload_path = settings.upload_path / document_id
    upload_path.mkdir(parents=True, exist_ok=True)
    
    file_path = upload_path / safe_filename
    
    with open(file_path, "wb") as f:
        f.write(contents)
    
    # Initialize processing status
    processing_status[document_id] = ProcessingStatus(
        document_id=document_id,
        status="pending",
        progress=0,
        message="Queued for processing",
    )
    
    # Start background processing
    background_tasks.add_task(
        process_document_background,
        file_path=file_path,
        document_id=document_id,
        file_type=file_type,
        filename=file.filename,
    )
    
    # Create initial metadata
    metadata = DocumentMetadata(
        id=document_id,
        filename=file.filename,
        file_type=file_type,
        file_size=file_size,
        page_count=0,  # Will be updated after processing
        processed=False,
    )
    
    return DocumentResponse(
        success=True,
        message="Document uploaded and queued for processing",
        document=metadata,
    )


@router.get("/upload/status/{document_id}", response_model=ProcessingStatus)
async def get_processing_status(document_id: str):
    """Get the processing status of an uploaded document."""
    # If not in memory, check if it exists in vector store (persistence)
    if document_id not in processing_status:
        try:
            vector_store = get_vector_store()
            chunks = vector_store.get_document_chunks(document_id)
            if chunks:
                # Document exists in index, restore status
                return ProcessingStatus(
                    document_id=document_id,
                    status="completed",
                    progress=100,
                    message="Processed (restored from index)",
                )
        except RuntimeError:
            pass
            
        raise HTTPException(status_code=404, detail="Document not found")
    
    return processing_status[document_id]
