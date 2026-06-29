"""
app/schemas/match.py – Pydantic schemas for Matching & Ranking API contracts.
"""

from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


# ──────────────────────────────────────────────────────────────────
# Request schemas
# ──────────────────────────────────────────────────────────────────
class MatchWeights(BaseModel):
    """
    Recruiter-adjustable coefficient weights for the hybrid scoring formula.
    All four weights should ideally sum to 1.0 but are normalised internally.
    """
    semantic: float = Field(default=0.30, ge=0.0, le=1.0)
    ontology: float = Field(default=0.40, ge=0.0, le=1.0)
    experience: float = Field(default=0.20, ge=0.0, le=1.0)
    domain: float = Field(default=0.10, ge=0.0, le=1.0)


class MatchRequest(BaseModel):
    """Body for POST /matching/{job_id}/match."""
    candidate_ids: Optional[List[str]] = Field(
        default=None,
        description="Explicit candidate IDs to evaluate. Evaluates all if omitted.",
    )
    weights: MatchWeights = Field(default_factory=MatchWeights)

    class Config:
        json_schema_extra = {
            "example": {
                "candidate_ids": ["cand_abc", "cand_def"],
                "weights": {
                    "semantic": 0.30,
                    "ontology": 0.40,
                    "experience": 0.20,
                    "domain": 0.10,
                },
            }
        }


# ──────────────────────────────────────────────────────────────────
# Response schemas
# ──────────────────────────────────────────────────────────────────
class ScoreBreakdown(BaseModel):
    """Individual pillar scores that compose the total hybrid score."""
    semantic_similarity: float = 0.0
    ontology_skills: float = 0.0
    experience_depth: float = 0.0
    domain_experience: float = 0.0


class CandidateRankEntry(BaseModel):
    """Single ranked candidate record within a MatchResponse."""
    rank: int
    candidate_id: str
    name: str
    total_score: float
    breakdown: ScoreBreakdown
    confidence_score: float
    explanations: List[str] = []
    missing_critical_skills: List[str] = []


class MatchResponse(BaseModel):
    """Full response from the hybrid matching & ranking endpoint."""
    job_id: str
    job_title: str
    total_evaluated: int
    rankings: List[CandidateRankEntry] = []
