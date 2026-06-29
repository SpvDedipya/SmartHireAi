"""
app/api/deps.py – Dependency injection providers.

All FastAPI route dependencies are centralised here.
Import and use them with `Depends(...)` in route handlers.
"""

from typing import Generator

from fastapi import Depends
from sqlmodel import Session

from app.database.db import get_session


# ──────────────────────────────────────────────────────────────────
# Database
# ──────────────────────────────────────────────────────────────────
def db_session() -> Generator[Session, None, None]:
    """
    Provides a SQLModel Session per HTTP request.
    Re-exported here so routes only need to import from `app.api.deps`.
    """
    yield from get_session()


# ──────────────────────────────────────────────────────────────────
# Service placeholders (Phase 3+ will replace with real implementations)
# ──────────────────────────────────────────────────────────────────
def get_jd_parser():
    """Dependency that returns the active JD Parser implementation."""
    from app.parsers.jd_parser import JDParser
    return JDParser()


def get_resume_parser():
    """Dependency that returns the active Resume Parser implementation."""
    from app.parsers.resume_parser import ResumeParser
    return ResumeParser()


def get_matching_service():
    """Dependency that returns the Semantic Matching Service."""
    from app.services.matching_service import MatchingService
    return MatchingService()


def get_ranker():
    """Dependency that returns the Candidate Ranker."""
    from app.services.ranker import CandidateRanker
    return CandidateRanker()
