"""
app/rag/kb_loader.py – Knowledge Base Loader interface.

Phase 2: Defines the interface only.
Phase 3: Loads the SQLite ontology database (skills_ontology +
         certifications_ontology tables) into memory for fast lookups.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class KnowledgeBaseLoader:
    """
    Loads and manages the local technology ontology knowledge base.

    Planned Phase 3 implementation:
        - load() reads ontology.db (seeded by seed_ontology.py script)
        - Exposes in-memory dict lookups: skill_siblings, cert_skills, domain_tags
        - Called once at application startup to avoid repeated DB hits
        - Reload endpoint for hot-swapping the knowledge base without restart
    """

    def load(self) -> None:
        """
        Loads the ontology from the configured ONTOLOGY_DB_PATH into memory.

        Raises:
            KnowledgeBaseError: If the ontology file is missing or corrupt.
        """
        logger.warning("KnowledgeBaseLoader.load() – Phase 2 stub, no-op.")

    def get_skill_siblings(self, skill: str) -> dict:
        """
        Returns a dict of {sibling_skill: similarity_weight} for the given skill.

        Example:
            get_skill_siblings("pytorch") → {"tensorflow": 0.85, "keras": 0.75}
        """
        logger.warning("KnowledgeBaseLoader.get_skill_siblings() – Phase 2 stub.")
        return {}

    def get_cert_skills(self, certification: str) -> dict:
        """
        Returns the skills implied by a given certification with their weights.

        Example:
            get_cert_skills("aws certified solutions architect")
            → {"aws": 1.0, "cloud computing": 0.8, "system design": 0.8}
        """
        logger.warning("KnowledgeBaseLoader.get_cert_skills() – Phase 2 stub.")
        return {}
