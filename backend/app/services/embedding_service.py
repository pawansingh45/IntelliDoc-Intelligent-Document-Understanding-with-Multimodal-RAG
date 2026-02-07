"""
Embedding Service

Generates embeddings for text and images using Hugging Face models:
- Text: sentence-transformers/all-MiniLM-L6-v2
- Images: openai/clip-vit-base-patch32

Embeddings are used for semantic search in the RAG pipeline.
"""

from typing import Optional, Union
import numpy as np
from PIL import Image

from sentence_transformers import SentenceTransformer
from transformers import CLIPProcessor, CLIPModel
import torch


class EmbeddingService:
    """
    Service for generating text and image embeddings.
    
    Uses efficient, locally-runnable models that provide
    high quality embeddings without requiring GPU.
    """
    
    def __init__(
        self,
        text_model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        clip_model_name: str = "openai/clip-vit-base-patch32",
    ):
        """
        Initialize embedding models.
        
        Args:
            text_model_name: Hugging Face model for text embeddings
            clip_model_name: CLIP model for image embeddings
        """
        self.text_model_name = text_model_name
        self.clip_model_name = clip_model_name
        
        # Determine device
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Embedding service using device: {self.device}")
        
        # Load text embedding model
        print(f"Loading text model: {text_model_name}")
        self.text_model = SentenceTransformer(text_model_name, device=self.device)
        self.text_embedding_dim = self.text_model.get_sentence_embedding_dimension()
        
        # Load CLIP model for images
        print(f"Loading CLIP model: {clip_model_name}")
        self.clip_model = CLIPModel.from_pretrained(clip_model_name)
        self.clip_processor = CLIPProcessor.from_pretrained(clip_model_name)
        self.clip_model.to(self.device)
        self.clip_model.eval()
        self.image_embedding_dim = self.clip_model.config.projection_dim
        
        print("Embedding models loaded successfully!")
    
    def embed_text(self, text: Union[str, list[str]]) -> np.ndarray:
        """
        Generate embeddings for text.
        
        Args:
            text: Single string or list of strings to embed
            
        Returns:
            numpy array of embeddings (n_texts x embedding_dim)
        """
        if isinstance(text, str):
            text = [text]
        
        # Clean empty strings
        text = [t if t.strip() else " " for t in text]
        
        embeddings = self.text_model.encode(
            text,
            convert_to_numpy=True,
            normalize_embeddings=True,  # L2 normalize for cosine similarity
            show_progress_bar=False,
        )
        
        return embeddings
    
    def embed_image(self, image: Union[Image.Image, list[Image.Image]]) -> np.ndarray:
        """
        Generate embeddings for images using CLIP.
        
        Args:
            image: Single PIL Image or list of images
            
        Returns:
            numpy array of embeddings (n_images x embedding_dim)
        """
        if isinstance(image, Image.Image):
            images = [image]
        else:
            images = image
        
        # Ensure RGB format
        images = [img.convert("RGB") if img.mode != "RGB" else img for img in images]
        
        # Process images
        inputs = self.clip_processor(images=images, return_tensors="pt", padding=True)
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Generate embeddings
        with torch.no_grad():
            image_features = self.clip_model.get_image_features(**inputs)
            
            # Normalize
            image_features = image_features / image_features.norm(dim=-1, keepdim=True)
        
        return image_features.cpu().numpy()
    
    def embed_text_for_image_search(self, query: str) -> np.ndarray:
        """
        Embed text query for image search using CLIP.
        
        This creates a text embedding in the same space as image embeddings,
        allowing text-to-image similarity search.
        
        Args:
            query: Text query
            
        Returns:
            numpy array embedding
        """
        inputs = self.clip_processor(text=[query], return_tensors="pt", padding=True)
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        with torch.no_grad():
            text_features = self.clip_model.get_text_features(**inputs)
            text_features = text_features / text_features.norm(dim=-1, keepdim=True)
        
        return text_features.cpu().numpy()
    
    def compute_similarity(
        self, 
        query_embedding: np.ndarray, 
        document_embeddings: np.ndarray
    ) -> np.ndarray:
        """
        Compute cosine similarity between query and document embeddings.
        
        Args:
            query_embedding: Single query embedding (1 x dim)
            document_embeddings: Matrix of document embeddings (n x dim)
            
        Returns:
            Array of similarity scores
        """
        # Ensure 2D
        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)
        
        # Normalize (should already be normalized, but just in case)
        query_norm = query_embedding / np.linalg.norm(query_embedding, axis=1, keepdims=True)
        doc_norm = document_embeddings / np.linalg.norm(document_embeddings, axis=1, keepdims=True)
        
        # Cosine similarity
        similarities = np.dot(query_norm, doc_norm.T).flatten()
        
        return similarities
    
    @property
    def embedding_dimension(self) -> int:
        """Get the dimension of text embeddings."""
        return self.text_embedding_dim
