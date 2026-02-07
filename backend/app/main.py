"""
FastAPI Application Entry Point

This is the main entry point for the Multimodal RAG backend.
It configures the FastAPI app, middleware, and registers all routers.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.services.embedding_service import EmbeddingService
from app.rag.vector_store import VectorStore
from app import dependencies


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifecycle - load models on startup, cleanup on shutdown.
    
    This ensures expensive model loading happens once at startup,
    not on every request.
    """
    settings = get_settings()
    
    print("Starting Multimodal RAG System...")
    print("Loading embedding models (this may take a moment)...")
    
    # Initialize embedding service with all required models
    embedding_service = EmbeddingService(
        text_model_name=settings.embedding_model,
        clip_model_name=settings.clip_model,
    )
    dependencies.set_embedding_service(embedding_service)
    
    print("Embedding models loaded successfully!")
    
    # Initialize vector store (loads existing index if available)
    vector_store = VectorStore(index_path=settings.faiss_path)
    dependencies.set_vector_store(vector_store)
    print("Vector store initialized!")
    
    print("System ready to accept requests!")
    
    yield  # Application runs here
    
    # Cleanup on shutdown
    print("Shutting down Multimodal RAG System...")
    try:
        vs = dependencies.get_vector_store()
        vs.save()
        print("Vector store saved!")
    except RuntimeError:
        pass


def create_app() -> FastAPI:
    """
    Factory function to create and configure the FastAPI application.
    
    Returns a fully configured FastAPI instance with all middleware
    and routers attached.
    """
    settings = get_settings()
    
    application = FastAPI(
        title="Intelligent Document Understanding API",
        description="""
        A production-grade Multimodal RAG system for understanding documents.
        
        Features:
        - Upload PDFs, images, and DOCX files
        - Automatic OCR and text extraction
        - Multimodal embeddings (text + images)
        - Semantic search with citations
        - Conversational question answering
        """,
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )
    
    # Configure CORS for frontend access
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Import routers here to avoid circular imports
    from app.routers import upload, query, documents
    
    # Register API routers
    application.include_router(upload.router, prefix="/api", tags=["Upload"])
    application.include_router(query.router, prefix="/api", tags=["Query"])
    application.include_router(documents.router, prefix="/api", tags=["Documents"])
    
    @application.get("/", tags=["Health"])
    async def root():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "service": "Multimodal RAG API",
            "version": "1.0.0",
        }
    
    @application.get("/health", tags=["Health"])
    async def health_check():
        """Detailed health check with component status."""
        try:
            embedding_ok = dependencies.get_embedding_service() is not None
        except RuntimeError:
            embedding_ok = False
        try:
            vector_ok = dependencies.get_vector_store() is not None
        except RuntimeError:
            vector_ok = False
            
        return {
            "status": "healthy",
            "components": {
                "embedding_service": embedding_ok,
                "vector_store": vector_ok,
            }
        }
    
    return application


# Create the application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
