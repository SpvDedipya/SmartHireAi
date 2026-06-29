"""
app/services/matching_service.py – Semantic Matching Service.

Orchestrates: EmbeddingService → FAISSService → OntologyEngine → HybridScoringEngine

Phase 2: Defines the orchestration contract only.
Phase 3: Wire all components together in score_all().
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from app.schemas.match import MatchWeights

logger = logging.getLogger(__name__)


class MatchingService:
    """
    High-level orchestrator for the full AI matching pipeline.

    Responsibility:
        Given a job description and a list of candidates, runs every
        scoring pillar and returns structured match results ready for ranking.

    Planned Phase 3 pipeline:
        1. Embed the JD text (EmbeddingService)
        2. FAISS retrieval of top-k candidate chunks
        3. Ontology expansion of JD required skills
        4. Hybrid scoring per candidate (HybridScoringEngine)
        5. Behavioral scoring (RedrobBehavioralScorer)
        6. Explainability generation (ExplainabilityEngine)
    """

    def score_all(
        self,
        job: Dict[str, Any],
        candidates: List[Dict[str, Any]],
        weights: MatchWeights,
    ) -> List[Dict[str, Any]]:
        """
        Scores every candidate against the job and returns unsorted results.
        """
        from app.scoring.hybrid_scoring import HybridScoringEngine
        scoring_engine = HybridScoringEngine()
        
        results = []
        for c in candidates:
            score_res = scoring_engine.score(job, c, weights)
            results.append({
                "candidate_id": c.get("id", ""),
                "name": c.get("name", ""),
                "total_score": score_res.get("total_score", 0.0),
                "breakdown": score_res.get("breakdown"),
                "confidence_score": score_res.get("confidence_score", 0.0),
                "explanations": score_res.get("explanations", []),
                "missing_critical_skills": score_res.get("missing_critical_skills", []),
            })
        return results
