"""
FAISS Vector Store

Manages the vector index for semantic search.
Supports adding, searching, and deleting document embeddings.
"""

import os
import json
import pickle
from pathlib import Path
from typing import Optional
import numpy as np
import faiss

from app.services.chunking_service import Chunk


class VectorStore:
    """
    FAISS-based vector store for document embeddings.
    
    Features:
    - Efficient similarity search
    - Persistence to disk
    - Metadata management
    - Document-level deletion
    """
    
    def __init__(
        self,
        index_path: Path,
        embedding_dim: int = 384,  # MiniLM dimension
    ):
        """
        Initialize vector store.
        
        Args:
            index_path: Directory for storing index files
            embedding_dim: Dimension of embeddings
        """
        self.index_path = Path(index_path)
        self.index_path.mkdir(parents=True, exist_ok=True)
        
        self.embedding_dim = embedding_dim
        
        # File paths
        self.index_file = self.index_path / "faiss.index"
        self.metadata_file = self.index_path / "metadata.json"
        self.id_map_file = self.index_path / "id_map.pkl"
        
        # Initialize or load index
        self.index: Optional[faiss.IndexFlatIP] = None
        self.metadata: dict[int, dict] = {}  # faiss_id -> metadata
        self.chunk_id_to_faiss_id: dict[str, int] = {}  # chunk_id -> faiss_id
        self.faiss_index_to_id: list[int] = []  # maps internal FAISS index to our faiss_id
        self.next_id: int = 0
        
        self._load_or_create_index()
    
    def _load_or_create_index(self):
        """Load existing index or create new one."""
        if self.index_file.exists():
            print(f"Loading existing FAISS index from {self.index_path}")
            self.index = faiss.read_index(str(self.index_file))
            
            # Load metadata
            if self.metadata_file.exists():
                with open(self.metadata_file, "r") as f:
                    raw_metadata = json.load(f)
                    self.metadata = {int(k): v for k, v in raw_metadata.items()}
            
            # Load ID mapping
            if self.id_map_file.exists():
                with open(self.id_map_file, "rb") as f:
                    data = pickle.load(f)
                    self.chunk_id_to_faiss_id = data.get("chunk_id_to_faiss_id", {})
                    self.faiss_index_to_id = data.get("faiss_index_to_id", [])
                    self.next_id = data.get("next_id", 0)
            
            print(f"Loaded index with {self.index.ntotal} vectors")
        else:
            print("Creating new FAISS index")
            # Use Inner Product for cosine similarity (embeddings are normalized)
            self.index = faiss.IndexFlatIP(self.embedding_dim)
            self.metadata = {}
            self.chunk_id_to_faiss_id = {}
            self.faiss_index_to_id = []
            self.next_id = 0
    
    def add(
        self,
        embeddings: np.ndarray,
        chunks: list[Chunk],
    ) -> list[int]:
        """
        Add embeddings with metadata to the index.
        
        Args:
            embeddings: numpy array of embeddings (n x dim)
            chunks: List of Chunk objects with metadata
            
        Returns:
            List of assigned FAISS IDs
        """
        if len(embeddings) != len(chunks):
            raise ValueError("Number of embeddings must match number of chunks")
        
        if embeddings.ndim == 1:
            embeddings = embeddings.reshape(1, -1)
        
        # Ensure float32
        embeddings = embeddings.astype(np.float32)
        
        # Add to index
        faiss_ids = []
        for i, chunk in enumerate(chunks):
            faiss_id = self.next_id
            self.next_id += 1
            
            # Store metadata
            self.metadata[faiss_id] = chunk.to_metadata()
            self.chunk_id_to_faiss_id[chunk.chunk_id] = faiss_id
            self.faiss_index_to_id.append(faiss_id)  # Track mapping from FAISS index to our ID
            faiss_ids.append(faiss_id)
        
        # Add embeddings to FAISS
        self.index.add(embeddings)
        
        return faiss_ids
    
    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        document_ids: Optional[list[str]] = None,
        threshold: float = 0.0,
    ) -> list[tuple[dict, float]]:
        """
        Search for similar chunks.
        
        Args:
            query_embedding: Query vector
            top_k: Number of results to return
            document_ids: Optional filter by document IDs
            threshold: Minimum similarity score
            
        Returns:
            List of (metadata, score) tuples
        """
        if self.index.ntotal == 0:
            return []
        
        # Ensure correct shape
        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)
        query_embedding = query_embedding.astype(np.float32)
        
        # Search more than needed if filtering
        search_k = top_k * 3 if document_ids else top_k
        search_k = min(search_k, self.index.ntotal)
        
        # Perform search
        scores, indices = self.index.search(query_embedding, search_k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:  # No more results
                continue
            
            if score < threshold:
                continue
            
            # Map FAISS internal index to our faiss_id
            if idx < len(self.faiss_index_to_id):
                faiss_id = self.faiss_index_to_id[idx]
            else:
                faiss_id = idx  # Fallback for legacy indices
            
            metadata = self.metadata.get(faiss_id)
            if metadata is None:
                continue
            
            # Apply document filter
            if document_ids and metadata.get("document_id") not in document_ids:
                continue
            
            results.append((metadata, float(score)))
            
            if len(results) >= top_k:
                break
        
        return results
    
    def delete_document(self, document_id: str) -> int:
        """
        Remove all chunks for a document.
        
        Note: FAISS IndexFlatIP doesn't support direct deletion,
        so we mark entries as deleted and rebuild periodically.
        
        Args:
            document_id: ID of document to remove
            
        Returns:
            Number of chunks removed
        """
        # Find all chunks for this document
        chunks_to_remove = []
        for faiss_id, meta in list(self.metadata.items()):
            if meta.get("document_id") == document_id:
                chunks_to_remove.append(faiss_id)
                chunk_id = meta.get("chunk_id")
                if chunk_id in self.chunk_id_to_faiss_id:
                    del self.chunk_id_to_faiss_id[chunk_id]
        
        # Mark as deleted (set metadata to None)
        for faiss_id in chunks_to_remove:
            self.metadata[faiss_id] = {"deleted": True}
        
        return len(chunks_to_remove)
    
    def get_document_chunks(self, document_id: str) -> list[dict]:
        """Get all chunks for a document."""
        chunks = []
        for meta in self.metadata.values():
            if meta.get("document_id") == document_id and not meta.get("deleted"):
                chunks.append(meta)
        return chunks
    
    def save(self):
        """Persist index and metadata to disk."""
        print(f"Saving FAISS index to {self.index_path}")
        
        # Save FAISS index
        faiss.write_index(self.index, str(self.index_file))
        
        # Save metadata
        with open(self.metadata_file, "w") as f:
            json.dump(self.metadata, f)
        
        # Save ID mapping
        with open(self.id_map_file, "wb") as f:
            pickle.dump({
                "chunk_id_to_faiss_id": self.chunk_id_to_faiss_id,
                "faiss_index_to_id": self.faiss_index_to_id,
                "next_id": self.next_id,
            }, f)
        
        print(f"Saved index with {self.index.ntotal} vectors")
    
    @property
    def total_chunks(self) -> int:
        """Get total number of chunks in index."""
        return self.index.ntotal if self.index else 0
    
    def clear(self):
        """Clear all data from the index."""
        self.index = faiss.IndexFlatIP(self.embedding_dim)
        self.metadata = {}
        self.chunk_id_to_faiss_id = {}
        self.faiss_index_to_id = []
        self.next_id = 0
        
        # Remove files
        for f in [self.index_file, self.metadata_file, self.id_map_file]:
            if f.exists():
                f.unlink()
