"""
app/prompts/explainability.py – Explainability prompt templates.

Phase 2: Defines prompt structures only.
Phase 3: These templates are populated with scoring data and sent to
         the Gemini API (or a local LLM) to produce polished,
         recruiter-friendly justification paragraphs.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────
# Prompt templates (Jinja2-style placeholders for Phase 3 rendering)
# ──────────────────────────────────────────────────────────────────

CANDIDATE_SUMMARY_TEMPLATE = """
You are an expert technical recruiter with 15 years of experience.
Given the following candidate scoring data, write a concise 3-sentence
recruiter summary explaining WHY this candidate received their score.
Be specific about skills, transferable equivalences, and any gaps.

Job Title: {job_title}
Candidate: {candidate_name}
Total Score: {total_score}/100

Score Breakdown:
  - Semantic Alignment: {semantic_score}%
  - Skill Ontology Match: {ontology_score}%
  - Experience Depth: {experience_score}%
  - Domain Expertise: {domain_score}%

Matched Skills: {matched_skills}
Transferable Matches: {transferable_matches}
Missing Critical Skills: {missing_skills}

Write the summary in a professional, objective tone.
"""

MISSING_SKILLS_TEMPLATE = """
Given the following missing critical skills for a candidate,
suggest 2-3 concrete ways the recruiter could verify if the candidate
has acquired these through adjacent experience or self-learning.

Missing Skills: {missing_skills}
Candidate Background: {candidate_summary}
"""


class ExplainabilityEngine:
    """
    Generates natural-language explanations for candidate rankings.

    Phase 2: Returns template stubs.
    Phase 3: Fills templates with real scoring data and calls Gemini API.
    """

    def generate_summary(self, context: Dict[str, Any]) -> str:
        """
        Generates a recruiter-facing summary for a candidate's match result.

        Args:
            context: Dict containing all scoring data fields.

        Returns:
            Formatted explanation string.
        """
        logger.warning("ExplainabilityEngine.generate_summary() – Phase 2 stub.")
        # TODO (Phase 3): format CANDIDATE_SUMMARY_TEMPLATE with context
        # and call Gemini API via google.generativeai
        return "⚠️  AI explanation generation not yet implemented (Phase 2)."

    def generate_gap_recommendations(self, context: Dict[str, Any]) -> List[str]:
        """
        Generates suggestions for addressing missing critical skill gaps.

        Args:
            context: Dict with missing_skills and candidate background.

        Returns:
            List of recommendation strings.
        """
        logger.warning("ExplainabilityEngine.generate_gap_recommendations() – Phase 2 stub.")
        return ["⚠️  Gap recommendations not yet implemented (Phase 2)."]
