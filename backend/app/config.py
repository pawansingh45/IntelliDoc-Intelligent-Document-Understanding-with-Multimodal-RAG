"""
Configuration management for the Multimodal RAG system.

Uses pydantic-settings for type-safe, environment-based configuration
with sensible defaults for local development.
"""

from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    All settings can be overridden via .env file or environment variables.
    Variable names are case-insensitive.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True
    
    # Model Configuration - Using efficient, locally-runnable models
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    clip_model: str = "openai/clip-vit-base-patch32"
    llm_model: str = "google/flan-t5-base"
    
    # Vector Store Configuration
    faiss_index_path: str = "./data/faiss_index"
    chunk_size: int = 300
    chunk_overlap: int = 50
    
    # File Storage
    upload_dir: str = "./data/uploads"
    max_file_size_mb: int = 50
    
    # OCR Configuration
    tesseract_path: str = "C:/Program Files/Tesseract-OCR/tesseract.exe"
    
    # Retrieval Settings
    top_k_results: int = 2
    similarity_threshold: float = 0.05
    
    @property
    def upload_path(self) -> Path:
        """Get upload directory as Path object, creating if needed."""
        path = Path(self.upload_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def faiss_path(self) -> Path:
        """Get FAISS index directory as Path object, creating if needed."""
        path = Path(self.faiss_index_path)
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def max_file_size_bytes(self) -> int:
        """Convert max file size from MB to bytes."""
        return self.max_file_size_mb * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached application settings.
    
    Uses lru_cache to ensure settings are only loaded once,
    improving performance and ensuring consistency.
    """
    return Settings()
