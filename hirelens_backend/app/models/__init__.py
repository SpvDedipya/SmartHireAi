"""
app/models/__init__.py

Convenience re-export so callers can do::

    from app.models import Job, Candidate, MatchResult
"""

from app.models.job import Job
from app.models.candidate import Candidate
from app.models.match import MatchResult

__all__ = ["Job", "Candidate", "MatchResult"]
