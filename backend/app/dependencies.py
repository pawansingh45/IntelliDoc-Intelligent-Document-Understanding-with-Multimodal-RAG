"""
Dependency injection for FastAPI routes.
This module provides access to shared services like embedding and vector store.
"""
from typing import Optional
from app.services.embedding_service import EmbeddingService
from app.rag.vector_store import VectorStore

# Global instances - initialized by main.py lifespan
_embedding_service: Optional[EmbeddingService] = None
_vector_store: Optional[VectorStore] = None


def set_embedding_service(service: EmbeddingService) -> None:
    """Set the global embedding service instance."""
    global _embedding_service
    _embedding_service = service


def set_vector_store(store: VectorStore) -> None:
    """Set the global vector store instance."""
    global _vector_store
    _vector_store = store


def get_embedding_service() -> EmbeddingService:
    """Get the embedding service instance."""
    if _embedding_service is None:
        raise RuntimeError("Embedding service not initialized. Wait for app startup.")
    return _embedding_service


def get_vector_store() -> VectorStore:
    """Get the vector store instance."""
    if _vector_store is None:
        raise RuntimeError("Vector store not initialized. Wait for app startup.")
    return _vector_store
