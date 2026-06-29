"""
app/models/candidate.py – Candidate profile database model.

Stored in the `candidates` table.
"""

import uuid
from typing import Optional, List

from sqlalchemy import Column
from sqlalchemy.types import JSON
from sqlmodel import Field, SQLModel

from app.database.base import TimestampMixin


class Candidate(TimestampMixin, table=True):
    """
    Persisted representation of a parsed candidate resume.
    """

    __tablename__ = "candidates"

    id: str = Field(
        default_factory=lambda: f"cand_{uuid.uuid4().hex[:10]}",
        primary_key=True,
        index=True,
    )
    name: str = Field(index=True)
    email: Optional[str] = Field(default=None)
    phone: Optional[str] = Field(default=None)
    raw_text: str = Field()
    skills: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))
    certifications: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))
    total_experience_years: float = Field(default=0.0)
    roles: Optional[List[dict]] = Field(default=None, sa_column=Column(JSON))
    education: Optional[List[dict]] = Field(default=None, sa_column=Column(JSON))
    projects: Optional[List[dict]] = Field(default=None, sa_column=Column(JSON))
    github: Optional[str] = Field(default=None)
    linkedin: Optional[str] = Field(default=None)
    portfolio: Optional[str] = Field(default=None)
    domain: Optional[str] = Field(default=None)
    notes: Optional[str] = Field(default=None)
    referral_status: Optional[str] = Field(default="none")
    referral_source: Optional[str] = Field(default=None)
    employee_name: Optional[str] = Field(default=None)
    employee_id: Optional[str] = Field(default=None)
    referral_notes: Optional[str] = Field(default=None)
    referral_date: Optional[str] = Field(default=None)
    priority: Optional[str] = Field(default="medium")
    expected_ctc: Optional[float] = Field(default=None)
    current_ctc: Optional[float] = Field(default=None)
    notice_period_days: Optional[int] = Field(default=None)
    availability: Optional[str] = Field(default=None)
    reason_for_recommendation: Optional[str] = Field(default=None)
    redrob_signals: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    status: str = Field(default="pending")   # pending | parsed | error
