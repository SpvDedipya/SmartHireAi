"""
app/models/match.py – Match result database model.

Stores one row per (job × candidate) evaluation result.
Stored in the `match_results` table.
"""

import uuid
from typing import Optional, List

from sqlalchemy import Column
from sqlalchemy.types import JSON
from sqlmodel import Field, SQLModel

from app.database.base import TimestampMixin


class MatchResult(TimestampMixin, table=True):
    """
    Persisted record of a single candidate ↔ job evaluation.

    Fields:
        id               Auto-generated UUID primary key.
        job_id           FK reference to jobs.id.
        candidate_id     FK reference to candidates.id.
        total_score      Weighted hybrid score 0–100.
        score_breakdown  JSON dict of individual pillar scores.
        confidence_score Reliability score 0–1.
        explanations     JSON list of natural-language explanation strings.
        missing_skills   JSON list of critical skills absent from the profile.
        rank             Ordinal rank within the job's candidate pool.
    """

    __tablename__ = "match_results"

    id: str = Field(
        default_factory=lambda: f"match_{uuid.uuid4().hex[:10]}",
        primary_key=True,
        index=True,
    )
    job_id: str = Field(index=True, foreign_key="jobs.id")
    candidate_id: str = Field(index=True, foreign_key="candidates.id")
    total_score: float = Field(default=0.0)
    score_breakdown: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    confidence_score: float = Field(default=0.0)
    explanations: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))
    missing_skills: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))
    rank: Optional[int] = Field(default=None)
