"""
app/knowledge_base/ontology.py – Ontology lookup engine interface.

Phase 2: Defines the interface only.
Phase 3: Wraps KnowledgeBaseLoader and provides query methods used by
         the scoring engine to map skills across framework families.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)


class OntologyEngine:
    """
    High-level query interface on top of the loaded knowledge base.

    Used by HybridScoringEngine to:
        1. Find the best transferable skill match for a required skill.
        2. Expand candidate skills via certification inference.
        3. Look up domain category for domain-experience scoring.

    Planned Phase 3 implementation:
        - Wraps KnowledgeBaseLoader (composition, not inheritance)
        - get_best_match(required_skill, candidate_skills) → (matched_skill, weight)
        - expand_with_certs(skills, certs) → Dict[str, float]  (skill → confidence)
    """

    def get_best_match(
        self, required_skill: str, candidate_skills: List[str]
    ) -> Tuple[str, float]:
        """
        Returns the (best_matching_skill, similarity_weight) pair from the
        candidate's skills list for a given required skill.

        Returns ("", 0.0) if no match is found.
        """
        logger.warning("OntologyEngine.get_best_match() – Phase 2 stub.")
        return ("", 0.0)

    def expand_with_certs(
        self, skills: List[str], certifications: List[str]
    ) -> Dict[str, float]:
        """
        Expands the raw skill list with certification-inferred skills,
        returning a unified {skill: confidence_weight} mapping.
        """
        logger.warning("OntologyEngine.expand_with_certs() – Phase 2 stub.")
        return {s.lower(): 1.0 for s in skills}
