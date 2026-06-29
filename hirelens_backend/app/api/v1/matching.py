"""
app/api/v1/matching.py – Hybrid matching & ranking API routes.

POST /matching/{job_id}/match:
    Evaluates all candidates in the talent pool against the given Job
    using the HybridScoringEngine (Phase 3) and returns a ranked list
    with per-pillar breakdowns and natural-language explanations.
"""

from __future__ import annotations

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlmodel import Session, select

from app.api.deps import db_session, get_matching_service, get_ranker
from app.core.errors import EntityNotFoundError
from app.models.candidate import Candidate
from app.models.job import Job
from app.schemas.match import (
    CandidateRankEntry,
    MatchRequest,
    MatchResponse,
    ScoreBreakdown,
)
from app.services.matching_service import MatchingService
from app.services.ranker import CandidateRanker

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/matching", tags=["Matching & Ranking"])


# ──────────────────────────────────────────────────────────────────
# POST /matching/{job_id}/match
# ──────────────────────────────────────────────────────────────────
@router.post(
    "/{job_id}/match",
    response_model=MatchResponse,
    status_code=status.HTTP_200_OK,
    summary="Match and rank candidates against a Job Description",
    description=(
        "Runs the Hybrid Scoring Engine over all candidates (or a specified subset). "
        "Supports recruiter-adjustable weight coefficients. "
        "Full AI logic plugged in Phase 3; returns mocked stubs in Phase 2."
    ),
)
def match_candidates(
    job_id: str,
    payload: MatchRequest = None,
    db: Session = Depends(db_session),
    matching_service: MatchingService = Depends(get_matching_service),
    ranker: CandidateRanker = Depends(get_ranker),
) -> MatchResponse:
    if payload is None:
        payload = MatchRequest()

    # Validate Job exists
    job = db.get(Job, job_id)
    if not job:
        raise EntityNotFoundError(f"Job '{job_id}' not found.")

    # Fetch candidates
    if payload.candidate_ids:
        candidates: List[Candidate] = [
            db.get(Candidate, cid)
            for cid in payload.candidate_ids
            if db.get(Candidate, cid)
        ]
    else:
        candidates = db.exec(select(Candidate)).all()

    logger.info(
        "Matching | job_id=%s | candidates=%d | weights=%s",
        job_id, len(candidates), payload.weights,
    )

    # Dump to dicts for scoring service
    job_dict = job.model_dump() if hasattr(job, "model_dump") else job.dict()
    candidates_dict = [c.model_dump() if hasattr(c, "model_dump") else c.dict() for c in candidates]

    # Score and rank candidates
    scored = matching_service.score_all(job_dict, candidates_dict, payload.weights)
    rankings = ranker.rank(scored)

    return MatchResponse(
        job_id=job_id,
        job_title=job.title,
        total_evaluated=len(rankings),
        rankings=rankings,
    )
