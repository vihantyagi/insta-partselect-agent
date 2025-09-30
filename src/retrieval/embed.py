"""
Embedding service using Sentence Transformers for text vectorization.
Converts text to numerical vectors for semantic search.
"""
import numpy as np
from typing import List, Union
from sentence_transformers import SentenceTransformer

from src.core.settings import settings


class EmbeddingService:
    """Service for text embedding operations."""

    def __init__(self):
        """Initialize the embedding model."""
        self.model_name = settings.embed_model
        self.model = None
        self._load_model()

    def _load_model(self) -> None:
        """Load the sentence transformer model."""
        try:
            self.model = SentenceTransformer(self.model_name)
            print(f"Loaded embedding model: {self.model_name}")
        except Exception as e:
            print(f"Error loading embedding model: {e}")
            self.model = None

    def embed_text(self, text: str) -> List[float]:
        """
        Convert a single text string to embedding vector.

        Args:
            text: Text to embed

        Returns:
            List of floats representing the embedding
        """
        if not self.model:
            raise RuntimeError("Embedding model not loaded")

        # Normalize text
        normalized_text = self._normalize_text(text)

        # Generate embedding
        embedding = self.model.encode(normalized_text)

        # Convert to list and ensure it's float32
        return embedding.astype(np.float32).tolist()

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Convert multiple texts to embedding vectors.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        if not self.model:
            raise RuntimeError("Embedding model not loaded")

        # Normalize all texts
        normalized_texts = [self._normalize_text(text) for text in texts]

        # Generate embeddings in batch
        embeddings = self.model.encode(normalized_texts)

        # Convert to list format
        return [emb.astype(np.float32).tolist() for emb in embeddings]

    def _normalize_text(self, text: str) -> str:
        """
        Normalize text for better embedding quality.

        Args:
            text: Raw text

        Returns:
            Normalized text
        """
        if not text:
            return ""

        # Basic normalization
        normalized = text.strip().lower()

        # Remove extra whitespace
        normalized = " ".join(normalized.split())

        return normalized

    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings from this model."""
        if not self.model:
            # all-MiniLM-L6-v2 has 384 dimensions
            return 384

        # Test with a small string to get actual dimension
        test_embedding = self.model.encode("test")
        return len(test_embedding)


# Global embedding service instance
embedding_service = EmbeddingService()