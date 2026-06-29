"""
app/rag/faiss_service.py – FAISS Vector Index Service interface.

Phase 2: Defines the public interface only.
Phase 3: Implement using faiss-cpu (IndexFlatIP for cosine similarity
         on normalised vectors).
"""

from __future__ import annotations

import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class FAISSService:
    """
    Manages an in-process FAISS index for ultra-fast nearest-neighbour
    candidate lookup.

    Planned Phase 3 implementation:
        - IndexFlatIP (inner product) on L2-normalised embeddings ≡ cosine sim
        - add_candidate(candidate_id, embedding) – inserts one vector
        - search(query_embedding, top_k) – returns top-k matching candidate IDs
        - clear() – flushes the index (called on server restart before re-indexing)
        - persist(path) / load(path) – save/restore index to disk
    """

    def add_candidate(self, candidate_id: str, embedding: List[float]) -> None:
        """Adds a candidate's embedding vector to the FAISS index."""
        logger.warning("FAISSService.add_candidate() – Phase 2 stub, no-op.")

    def search(
        self, query_embedding: List[float], top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Searches the FAISS index for the top_k most similar candidates.

        Returns:
            List of dicts: [{"candidate_id": str, "score": float}]
        """
        logger.warning("FAISSService.search() – Phase 2 stub, returning empty list.")
        return []

    def clear(self) -> None:
        """Resets the FAISS index."""
        logger.warning("FAISSService.clear() – Phase 2 stub, no-op.")
