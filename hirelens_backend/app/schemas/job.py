"""
app/schemas/job.py – Pydantic schemas for Job Description API contracts.

Keeps API shapes separate from DB models so both can evolve independently.
"""

from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


# ──────────────────────────────────────────────────────────────────
# Sub-schemas
# ──────────────────────────────────────────────────────────────────
class SkillCriterion(BaseModel):
    """A single skill requirement with weight and criticality flag."""
    skill: str
    weight: float = Field(default=1.0, ge=0.0, le=1.0)
    critical: bool = False


# ──────────────────────────────────────────────────────────────────
# Request schemas
# ──────────────────────────────────────────────────────────────────
class JobCreateRequest(BaseModel):
    """
    Payload to create a new Job Description entry.
    Either raw_text or a file upload (handled via Form/File) must be provided.
    """
    title: str = Field(..., min_length=3, max_length=200)
    raw_text: str = Field(..., min_length=20)

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Senior Machine Learning Engineer",
                "raw_text": (
                    "We are looking for a Senior ML Engineer with 5+ years "
                    "of Python, PyTorch, and production MLOps experience…"
                ),
            }
        }


# ──────────────────────────────────────────────────────────────────
# Response schemas
# ──────────────────────────────────────────────────────────────────
class ParsedJobIntent(BaseModel):
    """Structured hiring intent extracted by the JD Parser (Phase 3)."""
    required_skills: List[SkillCriterion] = []
    preferred_years: float = 0.0
    seniority: Optional[str] = None
    domain_focus: List[str] = []


class JobResponse(BaseModel):
    """Full Job resource returned by the API."""
    id: str
    title: str
    status: str
    preferred_years: float
    seniority: Optional[str]
    domain_focus: Optional[str]
    required_skills: Optional[List[SkillCriterion]]
    created_at: str

    class Config:
        from_attributes = True


class JobListItem(BaseModel):
    """Lightweight Job representation used in list responses."""
    id: str
    title: str
    status: str
    preferred_years: float
    created_at: str

    class Config:
        from_attributes = True


class JobUpdateRequest(BaseModel):
    """Payload to update an existing Job Description."""
    title: Optional[str] = None
    raw_text: Optional[str] = None
    preferred_years: Optional[float] = None
    seniority: Optional[str] = None
    domain_focus: Optional[str] = None
    required_skills: Optional[List[SkillCriterion]] = None
    status: Optional[str] = None

