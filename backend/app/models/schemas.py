"""
Pydantic models for API requests and responses.

These models provide type validation, serialization, and documentation
for all API endpoints.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ============================================================================
# Document Models
# ============================================================================

class DocumentMetadata(BaseModel):
    """Metadata for an uploaded document."""
    id: str = Field(..., description="Unique document identifier")
    filename: str = Field(..., description="Original filename")
    file_type: str = Field(..., description="File type (pdf, docx, image)")
    file_size: int = Field(..., description="File size in bytes")
    page_count: int = Field(default=1, description="Number of pages")
    uploaded_at: datetime = Field(default_factory=datetime.now)
    processed: bool = Field(default=False, description="Whether document has been processed")
    chunk_count: int = Field(default=0, description="Number of chunks created")


class DocumentResponse(BaseModel):
    """Response after document upload."""
    success: bool
    message: str
    document: Optional[DocumentMetadata] = None


class DocumentListResponse(BaseModel):
    """Response containing list of documents."""
    documents: list[DocumentMetadata]
    total: int


# ============================================================================
# Query Models
# ============================================================================

class QueryRequest(BaseModel):
    """Request for a single query."""
    question: str = Field(..., description="The question to answer", min_length=1)
    document_ids: Optional[list[str]] = Field(
        default=None, 
        description="Specific documents to search (None = all)"
    )
    top_k: int = Field(default=5, ge=1, le=20, description="Number of results to retrieve")


class Citation(BaseModel):
    """A citation referencing a source document."""
    document_id: str = Field(..., description="ID of source document")
    document_name: str = Field(..., description="Name of source document")
    page_number: int = Field(..., description="Page number (1-indexed)")
    chunk_text: str = Field(..., description="Relevant text snippet")
    relevance_score: float = Field(..., description="Similarity score (0-1)")


class QueryResponse(BaseModel):
    """Response to a query with answer and citations."""
    answer: str = Field(..., description="Generated answer")
    citations: list[Citation] = Field(default_factory=list)
    confidence: float = Field(..., ge=0, le=1, description="Confidence score")


# ============================================================================
# Chat Models
# ============================================================================

class ChatMessage(BaseModel):
    """A single message in a conversation."""
    role: str = Field(..., description="Role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.now)
    citations: Optional[list[Citation]] = None


class ChatRequest(BaseModel):
    """Request for chat interaction."""
    message: str = Field(..., description="User message", min_length=1)
    conversation_id: Optional[str] = Field(
        default=None,
        description="Conversation ID for context (None = new conversation)"
    )
    document_ids: Optional[list[str]] = Field(
        default=None,
        description="Documents to search"
    )


class ChatResponse(BaseModel):
    """Response from chat endpoint."""
    conversation_id: str
    message: ChatMessage
    citations: list[Citation]


# ============================================================================
# Processing Models
# ============================================================================

class ChunkMetadata(BaseModel):
    """Metadata for a document chunk stored in vector store."""
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    chunk_index: int
    content_type: str = Field(default="text", description="text or image")
    text: str


class ProcessingStatus(BaseModel):
    """Status of document processing."""
    document_id: str
    status: str = Field(..., description="pending, processing, completed, failed")
    progress: float = Field(default=0.0, ge=0, le=100)
    message: str = ""
