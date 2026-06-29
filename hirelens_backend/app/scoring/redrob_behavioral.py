"""
app/scoring/redrob_behavioral.py – Redrob Behavioral Scoring interface.

Phase 2: Defines the scoring contract only.
Phase 3: Implement additional behavioural signals that complement the
         technical hybrid score – cultural fit, leadership indicators,
         job-hop risk, and career trajectory momentum.
"""

from __future__ import annotations

import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)


class RedrobBehavioralScorer:
    """
    Computes supplemental behavioural and career-signal scores that
    are layered on top of the technical hybrid score.

    Planned Phase 3 signals:
        Career Progression Momentum
            Measures seniority trajectory across roles
            (e.g. Junior → Senior → Lead = positive trend).

        Role Stability Index
            Detects short-tenure patterns that may signal job-hop risk.
            Penalises if average tenure < 12 months across the last 3 roles.

        Achievement Density
            NLP-based detection of measurable impact statements
            (e.g. "reduced latency by 40%", "led a team of 8") in
            role descriptions.

        Domain Loyalty Signal
            Rewards candidates with deep focus in the target domain
            (e.g. 4 consecutive ML roles for an ML job).
    """

    def score(self, candidate: Dict[str, Any]) -> Dict[str, Any]:
        """
        Computes behavioural signals for a single candidate.

        Args:
            candidate: Serialised Candidate dict with roles history.

        Returns:
            dict with keys: behavioral_score, signals (dict of sub-scores),
                            behavioral_explanations (list of str)
        """
        logger.warning("RedrobBehavioralScorer.score() – Phase 2 stub.")
        return {
            "behavioral_score": 0.0,
            "signals": {
                "career_progression": 0.0,
                "role_stability": 0.0,
                "achievement_density": 0.0,
                "domain_loyalty": 0.0,
            },
            "behavioral_explanations": [
                "⚠️  Behavioral scoring not yet implemented (Phase 2)."
            ],
        }
