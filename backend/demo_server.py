"""
Simple Demo Backend - For quick website testing without ML model loading
This is a lightweight version for UI testing. Run the full main.py for actual RAG functionality.
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import uuid
import os

app = FastAPI(
    title="IntelliDoc Demo API",
    description="Demo backend for quick UI testing",
    version="1.0.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for demo
documents_db = {}
upload_dir = "./data/uploads"
os.makedirs(upload_dir, exist_ok=True)


# Pydantic models
class QueryRequest(BaseModel):
    question: str
    document_ids: Optional[List[str]] = None
    top_k: int = 5


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    document_ids: Optional[List[str]] = None


class Citation(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    chunk_text: str
    relevance_score: float


class QueryResponse(BaseModel):
    answer: str
    citations: List[Citation]
    confidence: float


# Routes
@app.get("/")
async def root():
    return {"status": "healthy", "service": "IntelliDoc Demo API", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "healthy", "components": {"demo_mode": True}}


@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload a document (demo mode - saves file but no processing)."""
    doc_id = str(uuid.uuid4())
    
    # Save file
    file_path = os.path.join(upload_dir, f"{doc_id}_{file.filename}")
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
    
    # Store metadata
    documents_db[doc_id] = {
        "id": doc_id,
        "filename": file.filename,
        "file_type": file.filename.split(".")[-1] if "." in file.filename else "unknown",
        "file_size": len(content),
        "page_count": 1,
        "chunk_count": 0,
        "uploaded_at": datetime.now().isoformat(),
        "processed": True,
    }
    
    return {"document": documents_db[doc_id]}


@app.get("/api/upload/status/{document_id}")
async def get_status(document_id: str):
    """Get upload/processing status."""
    if document_id not in documents_db:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {
        "document_id": document_id,
        "status": "completed",
        "progress": 100,
        "message": "Document processed successfully (demo mode)",
    }


@app.get("/api/documents")
async def list_documents():
    """List all documents."""
    return {"documents": list(documents_db.values())}


@app.get("/api/documents/{document_id}")
async def get_document(document_id: str):
    """Get document details."""
    if document_id not in documents_db:
        raise HTTPException(status_code=404, detail="Document not found")
    return documents_db[document_id]


@app.delete("/api/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document."""
    if document_id not in documents_db:
        raise HTTPException(status_code=404, detail="Document not found")
    del documents_db[document_id]
    return {"message": "Document deleted successfully"}


@app.post("/api/query")
async def query_documents(request: QueryRequest):
    """Answer a question (demo mode - returns sample response)."""
    
    # Sample citations for demo
    citations = []
    for doc in list(documents_db.values())[:2]:
        citations.append(Citation(
            document_id=doc["id"],
            document_name=doc["filename"],
            page_number=1,
            chunk_text="This is a sample excerpt from the document. In a fully configured system, this would contain relevant text from your uploaded documents.",
            relevance_score=0.95,
        ))
    
    return QueryResponse(
        answer=f"""Based on your documents, here's what I found about "{request.question}":

This is a **demo response**. The IntelliDoc system is running in demo mode, which means:

1. ✅ Document uploads work (files are saved)
2. ✅ The UI is fully functional
3. ⏳ Full RAG processing requires loading ML models (~2GB download on first run)

To enable full AI-powered answers with source citations, the backend needs to load:
- Sentence Transformers for text embeddings
- CLIP for image understanding
- Flan-T5 for answer generation

This typically takes 2-5 minutes on first startup while models download.""",
        citations=citations,
        confidence=0.85,
    )


@app.post("/api/chat")
async def chat(request: ChatRequest):
    """Chat with documents (demo mode)."""
    
    response = await query_documents(QueryRequest(
        question=request.message,
        document_ids=request.document_ids,
    ))
    
    return {
        "conversation_id": request.conversation_id or str(uuid.uuid4()),
        "message": {
            "role": "assistant",
            "content": response.answer,
            "citations": [c.model_dump() for c in response.citations],
        },
        "citations": [c.model_dump() for c in response.citations],
    }


if __name__ == "__main__":
    import uvicorn
    print("Starting IntelliDoc Demo Server...")
    print("📝 Demo mode: ML models not loaded for fast startup")
    print("🌐 API available at: http://localhost:8000")
    print("📖 API docs at: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)
