"""
app/schemas/candidate.py – Pydantic schemas for Candidate API contracts.
"""

from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


# ──────────────────────────────────────────────────────────────────
# Sub-schemas
# ──────────────────────────────────────────────────────────────────
class RoleExperience(BaseModel):
    """A single employment entry on a candidate's resume."""
    title: str
    company: str
    duration_months: int
    skills_used: List[str] = []
    description: Optional[str] = None


class ParsedCandidateProfile(BaseModel):
    """Fully structured profile produced by the Resume Parser (Phase 3)."""
    name: str
    email: Optional[str] = None
    skills: List[str] = []
    certifications: List[str] = []
    total_experience_years: float = 0.0
    roles: List[RoleExperience] = []


# ──────────────────────────────────────────────────────────────────
# Response schemas
# ──────────────────────────────────────────────────────────────────
class CandidateResponse(BaseModel):
    """Full Candidate resource returned by the API."""
    id: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    status: str
    total_experience_years: float = 0.0
    skills: Optional[List[str]] = []
    certifications: Optional[List[str]] = []
    education: Optional[List[dict]] = []
    projects: Optional[List[dict]] = []
    github: Optional[str] = None
    linkedin: Optional[str] = None
    portfolio: Optional[str] = None
    domain: Optional[str] = None
    notes: Optional[str] = None
    referral_status: str = "none"
    referral_source: Optional[str] = None
    employee_name: Optional[str] = None
    employee_id: Optional[str] = None
    referral_notes: Optional[str] = None
    referral_date: Optional[str] = None
    priority: str = "medium"
    expected_ctc: Optional[float] = None
    current_ctc: Optional[float] = None
    notice_period_days: Optional[int] = None
    availability: Optional[str] = None
    reason_for_recommendation: Optional[str] = None
    redrob_signals: Optional[dict] = None
    created_at: str

    class Config:
        from_attributes = True


class CandidateListItem(BaseModel):
    """Lightweight Candidate representation used in list responses."""
    id: str
    name: str
    status: str
    total_experience_years: float
    referral_status: str = "none"
    priority: str = "medium"
    created_at: str

    class Config:
        from_attributes = True


class CandidateUpdateRequest(BaseModel):
    """Payload to update an existing candidate."""
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    total_experience_years: Optional[float] = None
    skills: Optional[List[str]] = None
    certifications: Optional[List[str]] = None
    education: Optional[List[dict]] = None
    projects: Optional[List[dict]] = None
    github: Optional[str] = None
    linkedin: Optional[str] = None
    portfolio: Optional[str] = None
    domain: Optional[str] = None
    notes: Optional[str] = None
    referral_status: Optional[str] = None
    referral_source: Optional[str] = None
    employee_name: Optional[str] = None
    employee_id: Optional[str] = None
    referral_notes: Optional[str] = None
    referral_date: Optional[str] = None
    priority: Optional[str] = None
    expected_ctc: Optional[float] = None
    current_ctc: Optional[float] = None
    notice_period_days: Optional[int] = None
    availability: Optional[str] = None
    reason_for_recommendation: Optional[str] = None

