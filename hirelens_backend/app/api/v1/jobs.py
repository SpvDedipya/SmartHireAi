"""
app/api/v1/jobs.py – Job Description API routes.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, status, HTTPException
from sqlmodel import Session, select

from app.api.deps import db_session, get_jd_parser
from app.core.errors import EntityNotFoundError
from app.models.job import Job
from app.parsers.jd_parser import JDParser
from app.schemas.job import JobCreateRequest, JobListItem, JobResponse, JobUpdateRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["Jobs"])


# ──────────────────────────────────────────────────────────────────
# POST /jobs  – Register a Job Description
# ──────────────────────────────────────────────────────────────────
@router.post(
    "/",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new Job Description",
)
def create_job(
    payload: JobCreateRequest,
    db: Session = Depends(db_session),
    jd_parser: JDParser = Depends(get_jd_parser),
) -> JobResponse:
    logger.info("Creating job | title=%s", payload.title)

    # Parse intent
    parsed = jd_parser.parse(payload.raw_text)

    job = Job(
        id=f"job_{uuid.uuid4().hex[:10]}",
        title=payload.title,
        raw_text=payload.raw_text,
        required_skills=[s.model_dump() if hasattr(s, "model_dump") else s.dict() for s in parsed.required_skills],
        preferred_years=parsed.preferred_years,
        seniority=parsed.seniority,
        domain_focus=",".join(parsed.domain_focus),
        status="parsed",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    logger.info("Job registered | id=%s | status=parsed", job.id)
    return _to_job_response(job)


# ──────────────────────────────────────────────────────────────────
# GET /jobs – List all Jobs
# ──────────────────────────────────────────────────────────────────
@router.get(
    "/",
    response_model=List[JobListItem],
    summary="List all registered Job Descriptions",
)
def list_jobs(db: Session = Depends(db_session)) -> List[JobListItem]:
    jobs = db.exec(select(Job).order_by(Job.created_at.desc())).all()
    return [_to_job_list_item(j) for j in jobs]


# ──────────────────────────────────────────────────────────────────
# GET /jobs/{job_id} – Fetch a single Job
# ──────────────────────────────────────────────────────────────────
@router.get(
    "/{job_id}",
    response_model=JobResponse,
    summary="Retrieve a specific Job Description",
)
def get_job(job_id: str, db: Session = Depends(db_session)) -> JobResponse:
    job = db.get(Job, job_id)
    if not job:
        raise EntityNotFoundError(f"Job '{job_id}' not found.")
    return _to_job_response(job)


# ──────────────────────────────────────────────────────────────────
# PUT /jobs/{job_id} – Edit a Job
# ──────────────────────────────────────────────────────────────────
@router.put(
    "/{job_id}",
    response_model=JobResponse,
    summary="Update an existing Job Description",
)
def update_job(
    job_id: str,
    payload: JobUpdateRequest,
    db: Session = Depends(db_session)
) -> JobResponse:
    job = db.get(Job, job_id)
    if not job:
        raise EntityNotFoundError(f"Job '{job_id}' not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "required_skills" and value is not None:
            job.required_skills = [s.model_dump() if hasattr(s, "model_dump") else s.dict() for s in value]
        else:
            setattr(job, field, value)

    job.updated_at = datetime.now(timezone.utc)
    db.add(job)
    db.commit()
    db.refresh(job)
    return _to_job_response(job)


# ──────────────────────────────────────────────────────────────────
# DELETE /jobs/{job_id} – Delete a Job
# ──────────────────────────────────────────────────────────────────
@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Permanently delete a Job Description",
)
def delete_job(
    job_id: str, db: Session = Depends(db_session)
):
    job = db.get(Job, job_id)
    if not job:
        raise EntityNotFoundError(f"Job '{job_id}' not found.")

    # Also delete associated matches
    from app.models.match import MatchResult
    matches = db.exec(select(MatchResult).where(MatchResult.job_id == job_id)).all()
    for m in matches:
        db.delete(m)

    db.delete(job)
    db.commit()
    return None


# ──────────────────────────────────────────────────────────────────
# POST /jobs/{job_id}/duplicate – Duplicate a Job
# ──────────────────────────────────────────────────────────────────
@router.post(
    "/{job_id}/duplicate",
    response_model=JobResponse,
    summary="Duplicate a Job Description",
)
def duplicate_job(
    job_id: str, db: Session = Depends(db_session)
) -> JobResponse:
    job = db.get(Job, job_id)
    if not job:
        raise EntityNotFoundError(f"Job '{job_id}' not found.")

    dup = Job(
        id=f"job_{uuid.uuid4().hex[:10]}",
        title=f"{job.title} (Copy)",
        raw_text=job.raw_text,
        required_skills=job.required_skills,
        preferred_years=job.preferred_years,
        seniority=job.seniority,
        domain_focus=job.domain_focus,
        status=job.status
    )
    db.add(dup)
    db.commit()
    db.refresh(dup)
    return _to_job_response(dup)


# ──────────────────────────────────────────────────────────────────
# POST /jobs/{job_id}/archive – Archive a Job
# ──────────────────────────────────────────────────────────────────
@router.post(
    "/{job_id}/archive",
    response_model=JobResponse,
    summary="Archive a Job Description",
)
def archive_job(
    job_id: str, db: Session = Depends(db_session)
) -> JobResponse:
    job = db.get(Job, job_id)
    if not job:
        raise EntityNotFoundError(f"Job '{job_id}' not found.")

    job.status = "archived"
    job.updated_at = datetime.now(timezone.utc)
    db.add(job)
    db.commit()
    db.refresh(job)
    return _to_job_response(job)


# ──────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────
def _to_job_response(job: Job) -> JobResponse:
    from app.schemas.job import SkillCriterion
    req_skills = []
    if job.required_skills:
        for s in job.required_skills:
            req_skills.append(
                SkillCriterion(
                    skill=s.get("skill"),
                    weight=s.get("weight", 1.0),
                    critical=s.get("critical", False)
                )
            )
    return JobResponse(
        id=job.id,
        title=job.title,
        status=job.status,
        preferred_years=job.preferred_years,
        seniority=job.seniority,
        domain_focus=job.domain_focus,
        required_skills=req_skills,
        created_at=job.created_at.isoformat(),
    )


def _to_job_list_item(job: Job) -> JobListItem:
    return JobListItem(
        id=job.id,
        title=job.title,
        status=job.status,
        preferred_years=job.preferred_years,
        created_at=job.created_at.isoformat(),
    )
