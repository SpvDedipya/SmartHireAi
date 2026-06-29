"""
app/embeddings/embedder.py – Embedding Service interface.

Phase 2: Defines the interface only.
Phase 3: Implement using Sentence Transformers (all-MiniLM-L6-v2) locally,
         or Google text-embedding-004 via the Gemini API.
"""

from __future__ import annotations

import logging
from typing import List

import numpy as np

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Converts text into dense vector embeddings for semantic similarity search.

    Planned Phase 3 implementation:
        - Load SentenceTransformer model once at startup (singleton pattern)
        - Expose encode(text) → np.ndarray
        - Expose encode_batch(texts) → List[np.ndarray] for bulk operations
        - Normalise embeddings (L2) for cosine similarity via dot product
        - Optional: GPU acceleration via device="cuda" flag
    """

    def encode(self, text: str) -> List[float]:
        """
        Encodes a single text string into a float vector.

        Args:
            text: Input text to embed.

        Returns:
            Dense embedding vector as a list of floats.

        Raises:
            EmbeddingError: If the model is unavailable.
        """
        logger.warning("EmbeddingService.encode() – Phase 2 stub, returning zero vector.")
        # TODO (Phase 3): return self._model.encode(text, normalize_embeddings=True).tolist()
        return [0.0] * 384  # Matches all-MiniLM-L6-v2 dimension

    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Encodes a batch of texts efficiently.

        Args:
            texts: List of input strings.

        Returns:
            List of embedding vectors.
        """
        logger.warning("EmbeddingService.encode_batch() – Phase 2 stub.")
        return [[0.0] * 384 for _ in texts]
