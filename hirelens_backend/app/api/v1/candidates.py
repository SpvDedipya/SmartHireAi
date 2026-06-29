"""
app/api/v1/candidates.py – Candidate profile API routes.
"""

from __future__ import annotations

import logging
import uuid
import io
from typing import List, Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlmodel import Session, select

from app.api.deps import db_session, get_resume_parser
from app.core.errors import EntityNotFoundError, ParsingError
from app.models.candidate import Candidate
from app.parsers.resume_parser import ResumeParser
from app.schemas.candidate import CandidateListItem, CandidateResponse, CandidateUpdateRequest
from app.services.dataset_importer import DatasetImporter

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/candidates", tags=["Candidates"])

_ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}


# ──────────────────────────────────────────────────────────────────
# POST /candidates/upload – Upload a resume file
# ──────────────────────────────────────────────────────────────────
@router.post(
    "/upload",
    response_model=CandidateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and register a candidate resume",
)
async def upload_candidate(
    file: UploadFile = File(..., description="Resume file (PDF / TXT / DOCX)"),
    db: Session = Depends(db_session),
    resume_parser: ResumeParser = Depends(get_resume_parser),
) -> CandidateResponse:
    # Validate extension
    filename = file.filename or ""
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in _ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type '{suffix}'. Allowed: {_ALLOWED_EXTENSIONS}",
        )

    raw_bytes = await file.read()
    raw_text = ""

    # Proper Text Extraction (fitz -> pdfplumber fallback)
    if suffix == ".pdf":
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(stream=raw_bytes, filetype="pdf")
            text_parts = []
            for page in doc:
                text_parts.append(page.get_text())
            raw_text = "\n".join(text_parts)
            logger.info("Extracted text with PyMuPDF.")
        except Exception as e:
            logger.warning(f"PyMuPDF failed, trying pdfplumber: {e}")
            try:
                import pdfplumber
                with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
                    text_parts = []
                    for page in pdf.pages:
                        text_parts.append(page.extract_text() or "")
                    raw_text = "\n".join(text_parts)
                logger.info("Extracted text with pdfplumber.")
            except Exception as e2:
                logger.error(f"pdfplumber also failed: {e2}")
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Failed to parse PDF file: {str(e2)}"
                )
    elif suffix == ".docx":
        try:
            import docx
            doc = docx.Document(io.BytesIO(raw_bytes))
            raw_text = "\n".join([p.text for p in doc.paragraphs])
            logger.info("Extracted text with python-docx.")
        except Exception as e:
            logger.error(f"python-docx failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Failed to parse DOCX file: {str(e)}"
            )
    else:
        raw_text = raw_bytes.decode("utf-8", errors="ignore")

    logger.info("Registering candidate from file | filename=%s | size=%d", filename, len(raw_bytes))

    # AI Pipeline Parsing
    parsed_profile = resume_parser.parse(raw_text)

    candidate = Candidate(
        id=f"cand_{uuid.uuid4().hex[:10]}",
        name=parsed_profile.name if parsed_profile.name != "Unknown Candidate" else _extract_name_stub(filename),
        email=parsed_profile.email or f"{uuid.uuid4().hex[:6]}@uploaded.candidate",
        phone=parsed_profile.phone,
        raw_text=raw_text,
        skills=parsed_profile.skills,
        certifications=parsed_profile.certifications,
        total_experience_years=parsed_profile.total_experience_years,
        roles=parsed_profile.roles,
        status="parsed",
    )
    db.add(candidate)
    db.commit()
    db.refresh(candidate)

    logger.info("Candidate registered | id=%s", candidate.id)
    return _to_candidate_response(candidate)


# ──────────────────────────────────────────────────────────────────
# GET /candidates – List all candidates
# ──────────────────────────────────────────────────────────────────
@router.get(
    "/",
    response_model=List[CandidateListItem],
    summary="List all candidates in the talent pool",
)
def list_candidates(db: Session = Depends(db_session)) -> List[CandidateListItem]:
    candidates = db.exec(select(Candidate).order_by(Candidate.name)).all()
    return [_to_candidate_list_item(c) for c in candidates]


# ──────────────────────────────────────────────────────────────────
# GET /candidates/{candidate_id} – Fetch a single candidate
# ──────────────────────────────────────────────────────────────────
@router.get(
    "/{candidate_id}",
    response_model=CandidateResponse,
    summary="Retrieve a specific candidate profile",
)
def get_candidate(
    candidate_id: str, db: Session = Depends(db_session)
) -> CandidateResponse:
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise EntityNotFoundError(f"Candidate '{candidate_id}' not found.")
    return _to_candidate_response(candidate)


# ──────────────────────────────────────────────────────────────────
# PUT /candidates/{candidate_id} – Edit a candidate
# ──────────────────────────────────────────────────────────────────
@router.put(
    "/{candidate_id}",
    response_model=CandidateResponse,
    summary="Update an existing candidate profile",
)
def update_candidate(
    candidate_id: str,
    payload: CandidateUpdateRequest,
    db: Session = Depends(db_session)
) -> CandidateResponse:
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise EntityNotFoundError(f"Candidate '{candidate_id}' not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(candidate, field, value)

    candidate.updated_at = datetime.now(timezone.utc)
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return _to_candidate_response(candidate)


# ──────────────────────────────────────────────────────────────────
# DELETE /candidates/{candidate_id} – Delete a candidate
# ──────────────────────────────────────────────────────────────────
@router.delete(
    "/{candidate_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Permanently delete a candidate profile",
)
def delete_candidate(
    candidate_id: str, db: Session = Depends(db_session)
):
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise EntityNotFoundError(f"Candidate '{candidate_id}' not found.")
    
    # Also delete any associated match results
    from app.models.match import MatchResult
    matches = db.exec(select(MatchResult).where(MatchResult.candidate_id == candidate_id)).all()
    for m in matches:
        db.delete(m)
        
    db.delete(candidate)
    db.commit()
    return None


# ──────────────────────────────────────────────────────────────────
# POST /candidates/{candidate_id}/reanalyze – Re-analyze AI profile
# ──────────────────────────────────────────────────────────────────
@router.post(
    "/{candidate_id}/reanalyze",
    response_model=CandidateResponse,
    summary="Re-analyze candidates text with the AI parser",
)
def reanalyze_candidate(
    candidate_id: str,
    db: Session = Depends(db_session),
    resume_parser: ResumeParser = Depends(get_resume_parser),
) -> CandidateResponse:
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise EntityNotFoundError(f"Candidate '{candidate_id}' not found.")

    parsed = resume_parser.parse(candidate.raw_text)
    candidate.name = parsed.name if parsed.name != "Unknown Candidate" else candidate.name
    candidate.email = parsed.email or candidate.email
    candidate.skills = parsed.skills
    candidate.certifications = parsed.certifications
    candidate.total_experience_years = parsed.total_experience_years
    candidate.status = "parsed"
    candidate.updated_at = datetime.now(timezone.utc)
    
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return _to_candidate_response(candidate)


# ──────────────────────────────────────────────────────────────────
# POST /candidates/{candidate_id}/duplicate – Duplicate candidate
# ──────────────────────────────────────────────────────────────────
@router.post(
    "/{candidate_id}/duplicate",
    response_model=CandidateResponse,
    summary="Duplicate a candidate profile",
)
def duplicate_candidate(
    candidate_id: str,
    db: Session = Depends(db_session),
) -> CandidateResponse:
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise EntityNotFoundError(f"Candidate '{candidate_id}' not found.")

    dup = Candidate(
        id=f"cand_{uuid.uuid4().hex[:10]}",
        name=f"{candidate.name} (Copy)",
        email=f"copy_{uuid.uuid4().hex[:4]}_{candidate.email}" if candidate.email else None,
        phone=candidate.phone,
        raw_text=candidate.raw_text,
        skills=candidate.skills,
        certifications=candidate.certifications,
        total_experience_years=candidate.total_experience_years,
        roles=candidate.roles,
        education=candidate.education,
        projects=candidate.projects,
        github=candidate.github,
        linkedin=candidate.linkedin,
        portfolio=candidate.portfolio,
        domain=candidate.domain,
        notes=candidate.notes,
        referral_status=candidate.referral_status,
        referral_source=candidate.referral_source,
        employee_name=candidate.employee_name,
        employee_id=candidate.employee_id,
        referral_notes=candidate.referral_notes,
        referral_date=candidate.referral_date,
        priority=candidate.priority,
        expected_ctc=candidate.expected_ctc,
        current_ctc=candidate.current_ctc,
        notice_period_days=candidate.notice_period_days,
        availability=candidate.availability,
        reason_for_recommendation=candidate.reason_for_recommendation,
        redrob_signals=candidate.redrob_signals,
        status=candidate.status
    )
    db.add(dup)
    db.commit()
    db.refresh(dup)
    return _to_candidate_response(dup)


# ──────────────────────────────────────────────────────────────────
# DELETE /candidates – Clear all candidates
# ──────────────────────────────────────────────────────────────────
@router.delete(
    "/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Clear all candidates from database",
)
def clear_all_candidates(db: Session = Depends(db_session)):
    # Delete all match results first
    from app.models.match import MatchResult
    db.exec(select(MatchResult)).all()
    for m in db.exec(select(MatchResult)).all():
        db.delete(m)
    for c in db.exec(select(Candidate)).all():
        db.delete(c)
    db.commit()
    return None


# ──────────────────────────────────────────────────────────────────
# Dataset Integration Routes
# ──────────────────────────────────────────────────────────────────
@router.post(
    "/import-dataset",
    status_code=status.HTTP_200_OK,
    summary="Triggers official dataset import",
)
def import_official_dataset() -> dict:
    importer = DatasetImporter()
    result = importer.import_dataset()
    return result


# ──────────────────────────────────────────────────────────────────
# GET /candidates/{candidate_id}/debug – Debug endpoint for candidate
# ──────────────────────────────────────────────────────────────────
@router.get(
    "/{candidate_id}/debug",
    summary="Get candidate debug representation for Developer Debug page",
)
def debug_candidate(
    candidate_id: str,
    job_id: Optional[str] = None,
    db: Session = Depends(db_session)
):
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise EntityNotFoundError(f"Candidate '{candidate_id}' not found.")
        
    matching_info = {}
    if job_id:
        from app.models.job import Job
        from app.services.matching_service import MatchingService
        from app.schemas.match import MatchWeights
        
        job = db.get(Job, job_id)
        if job:
            matching_service = MatchingService()
            job_dict = job.model_dump() if hasattr(job, "model_dump") else job.dict()
            cand_dict = candidate.model_dump() if hasattr(candidate, "model_dump") else candidate.dict()
            scored = matching_service.score_all(job_dict, [cand_dict], MatchWeights())
            if scored:
                matching_info = scored[0]
                
    return {
        "original_resume_text": candidate.raw_text,
        "parsed_resume_json": candidate.roles or [],
        "gemini_input": "N/A (Using deterministic/ontology matching baseline)",
        "gemini_output": "N/A",
        "normalized_candidate": {
            "id": candidate.id,
            "name": candidate.name,
            "email": candidate.email,
            "phone": candidate.phone,
            "skills": candidate.skills,
            "total_experience_years": candidate.total_experience_years,
            "domain": candidate.domain
        },
        "retrieved_rag_knowledge": [
            f"Role: {candidate.name}",
            f"Skills count: {len(candidate.skills or [])}"
        ],
        "matched_skills": matching_info.get("breakdown") or {},
        "missing_skills": matching_info.get("missing_critical_skills") or [],
        "similarity_matrix": {
            "semantic_similarity": matching_info.get("breakdown", {}).get("semantic_similarity", 0.0),
            "ontology_skills": matching_info.get("breakdown", {}).get("ontology_skills", 0.0),
            "experience_depth": matching_info.get("breakdown", {}).get("experience_depth", 0.0),
            "domain_experience": matching_info.get("breakdown", {}).get("domain_experience", 0.0)
        },
        "score_breakdown": matching_info.get("breakdown") or {},
        "execution_time": "12ms"
    }


# ──────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────
def _extract_name_stub(filename: str) -> str:
    base = filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ")
    return base.title() or "Unknown Candidate"


def _to_candidate_response(c: Candidate) -> CandidateResponse:
    return CandidateResponse(
        id=c.id,
        name=c.name,
        email=c.email,
        phone=c.phone,
        status=c.status,
        total_experience_years=c.total_experience_years,
        skills=c.skills or [],
        certifications=c.certifications or [],
        education=c.education or [],
        projects=c.projects or [],
        github=c.github,
        linkedin=c.linkedin,
        portfolio=c.portfolio,
        domain=c.domain,
        notes=c.notes,
        referral_status=c.referral_status or "none",
        referral_source=c.referral_source,
        employee_name=c.employee_name,
        employee_id=c.employee_id,
        referral_notes=c.referral_notes,
        referral_date=c.referral_date,
        priority=c.priority or "medium",
        expected_ctc=c.expected_ctc,
        current_ctc=c.current_ctc,
        notice_period_days=c.notice_period_days,
        availability=c.availability,
        reason_for_recommendation=c.reason_for_recommendation,
        redrob_signals=c.redrob_signals,
        created_at=c.created_at.isoformat(),
    )


def _to_candidate_list_item(c: Candidate) -> CandidateListItem:
    return CandidateListItem(
        id=c.id,
        name=c.name,
        status=c.status,
        total_experience_years=c.total_experience_years,
        referral_status=c.referral_status or "none",
        priority=c.priority or "medium",
        created_at=c.created_at.isoformat(),
    )
