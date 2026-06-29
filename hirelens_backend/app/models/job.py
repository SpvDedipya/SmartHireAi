"""
app/models/job.py – Job Description database model.

Stored in the `jobs` table.
"""

import uuid
from typing import Optional, List
from datetime import datetime, timezone

from sqlalchemy import Column
from sqlalchemy.types import JSON
from sqlmodel import Field, SQLModel

from app.database.base import TimestampMixin


class Job(TimestampMixin, table=True):
    """
    Persisted representation of a parsed Job Description.

    Fields:
        id              Auto-generated UUID (primary key).
        title           Role title extracted from the JD text.
        raw_text        Original unprocessed JD text.
        required_skills JSON list of SkillCriterion objects (set during Phase 3 parsing).
        preferred_years Minimum years of experience requested.
        seniority       Inferred seniority level (Junior / Mid / Senior / Lead).
        domain_focus    Comma-separated domain tags (ML, Backend, DevOps …).
        status          Processing status: pending | parsed | error.
    """

    __tablename__ = "jobs"

    id: str = Field(
        default_factory=lambda: f"job_{uuid.uuid4().hex[:10]}",
        primary_key=True,
        index=True,
    )
    title: str = Field(index=True)
    raw_text: str = Field()
    required_skills: Optional[List[dict]] = Field(
        default=None, sa_column=Column(JSON)
    )
    preferred_years: float = Field(default=0.0)
    seniority: Optional[str] = Field(default=None)
    domain_focus: Optional[str] = Field(default=None)
    status: str = Field(default="pending")   # pending | parsed | error
