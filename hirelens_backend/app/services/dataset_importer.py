"""
app/services/dataset_importer.py – Redrob Challenge Dataset Importer.
"""

import os
import json
import logging
from typing import List, Dict, Any, Tuple
from sqlmodel import Session, select
from datetime import datetime, timezone

from app.database.db import engine
from app.models.candidate import Candidate

logger = logging.getLogger(__name__)

DATASET_ROOT = r"c:\Users\Sandi\.gemini\antigravity\scratch\SmartHireAi\[PUB] India_runs_data_and_ai_challenge\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge"

class DatasetImporter:
    """
    Scans the official Redrob dataset directory, detects candidate files,
    parses JSON/JSONL/CSV candidate profiles, and imports them into
    the shared sqlite Candidate table.
    """

    def __init__(self, dataset_dir: str = DATASET_ROOT):
        self.dataset_dir = dataset_dir

    def discover_files(self) -> List[str]:
        """Discovers and returns list of paths to all files in dataset dir."""
        if not os.path.exists(self.dataset_dir):
            logger.error(f"Dataset directory not found: {self.dataset_dir}")
            return []
        
        files = []
        for root, _, filenames in os.walk(self.dataset_dir):
            for filename in filenames:
                if not filename.startswith("."):
                    files.append(os.path.join(root, filename))
        return files

    def import_dataset(self) -> Dict[str, Any]:
        """
        Orchestrates finding and importing candidate records.
        """
        files = self.discover_files()
        imported_count = 0
        failed_count = 0
        failed_records = []
        
        candidates_jsonl = None
        sample_candidates_json = None
        
        for f in files:
            name = os.path.basename(f)
            if name == "candidates.jsonl":
                candidates_jsonl = f
            elif name == "sample_candidates.json":
                sample_candidates_json = f

        # Prefer candidates.jsonl since it is the official complete dataset
        target_file = candidates_jsonl or sample_candidates_json
        if not target_file:
            return {
                "status": "error",
                "message": f"No candidates.jsonl or sample_candidates.json found in {self.dataset_dir}",
                "files_found": [os.path.basename(f) for f in files],
                "imported": 0,
                "failed": 0
            }

        logger.info(f"Importing dataset from target file: {target_file}")
        
        with Session(engine) as session:
            # We will read file line by line for jsonl, or read whole list for json
            if target_file.endswith(".jsonl"):
                try:
                    with open(target_file, "r", encoding="utf-8", errors="ignore") as f:
                        for line_idx, line in enumerate(f, start=1):
                            if not line.strip():
                                continue
                            try:
                                record = json.loads(line)
                                if self._import_record(record, session):
                                    imported_count += 1
                                else:
                                    failed_count += 1
                                    failed_records.append(f"Line {line_idx}: duplicate or validation skipped")
                            except Exception as e:
                                failed_count += 1
                                failed_records.append(f"Line {line_idx}: {str(e)}")
                            # Commit in batches of 100
                            if imported_count % 100 == 0:
                                session.commit()
                except Exception as e:
                    logger.error(f"Error reading JSONL dataset: {e}")
                    return {"status": "error", "message": str(e), "imported": imported_count, "failed": failed_count}
            else: # JSON array
                try:
                    with open(target_file, "r", encoding="utf-8", errors="ignore") as f:
                        records = json.load(f)
                        for idx, record in enumerate(records, start=1):
                            try:
                                if self._import_record(record, session):
                                    imported_count += 1
                                else:
                                    failed_count += 1
                                    failed_records.append(f"Index {idx}: duplicate or skipped")
                            except Exception as e:
                                failed_count += 1
                                failed_records.append(f"Index {idx}: {str(e)}")
                except Exception as e:
                    logger.error(f"Error reading JSON dataset: {e}")
                    return {"status": "error", "message": str(e), "imported": imported_count, "failed": failed_count}
            
            session.commit()
            
        logger.info(f"Import completed. Imported: {imported_count}, Failed/Skipped: {failed_count}")
        return {
            "status": "success",
            "target_file": os.path.basename(target_file),
            "files_found": [os.path.basename(f) for f in files],
            "imported": imported_count,
            "failed": failed_count,
            "failed_details": failed_records[:20],  # Return first 20 errors
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    def _import_record(self, record: Dict[str, Any], session: Session) -> bool:
        """
        Validates schema, maps fields, normalizes skills, and inserts candidate
        if not already exists. Returns True if imported successfully.
        """
        # Validate minimal schema fields
        cand_id = record.get("candidate_id")
        profile = record.get("profile")
        if not cand_id or not profile:
            logger.warning(f"Skipping record: missing candidate_id or profile structure")
            return False
        
        # Check duplicate
        existing = session.get(Candidate, cand_id)
        if existing:
            # Skip importing to prevent overwrite
            return False

        # Extract name, email, phone, skills, certifications, roles, education, projects, etc.
        name = profile.get("anonymized_name") or "Anonymized Candidate"
        email = profile.get("email") or f"{cand_id.lower()}@anonymized.redrob"
        phone = profile.get("phone")
        
        # Total experience
        exp_years = float(profile.get("years_of_experience") or 0.0)
        
        # Skills extraction and normalization
        skills_raw = record.get("skills") or []
        skills_list = []
        for s in skills_raw:
            sname = s.get("name")
            if sname:
                normalized = self._normalize_skill_name(sname)
                skills_list.append(normalized)
        skills_list = sorted(list(set(skills_list)))
        
        # Certifications
        certs_raw = record.get("certifications") or []
        certs_list = []
        for c in certs_raw:
            cname = c.get("name")
            if cname:
                certs_list.append(cname)
                
        # Roles (Career History)
        roles = record.get("career_history") or []
        
        # Education
        education = record.get("education") or []
        
        # Redrob behavioral signals
        redrob_signals = record.get("redrob_signals") or {}
        
        # Deduce other metadata from redrob_signals
        expected_ctc = None
        expected_salary_range = redrob_signals.get("expected_salary_range_inr_lpa")
        if expected_salary_range:
            # Store expected average CTC
            min_sal = expected_salary_range.get("min") or 0.0
            max_sal = expected_salary_range.get("max") or 0.0
            expected_ctc = (min_sal + max_sal) / 2.0
            
        notice_period_days = redrob_signals.get("notice_period_days")
        availability = "Immediate" if notice_period_days == 0 else f"{notice_period_days} Days"
        willing_to_relocate = redrob_signals.get("willing_to_relocate")
        preferred_work_mode = redrob_signals.get("preferred_work_mode")
        
        # Aggregate raw text representation for searching/matching
        history_desc = "\n".join([f"{r.get('title')} at {r.get('company')}: {r.get('description')}" for r in roles if r.get('description')])
        edu_desc = "\n".join([f"{e.get('degree')} in {e.get('field_of_study')} from {e.get('institution')}" for e in education])
        skills_desc = ", ".join(skills_list)
        raw_text = f"Candidate Profile: {name}\nHeadline: {profile.get('headline')}\nSummary: {profile.get('summary')}\nSkills: {skills_desc}\nExperience: {history_desc}\nEducation: {edu_desc}"

        # Setup SQLAlchemy model instance
        candidate = Candidate(
            id=cand_id,
            name=name,
            email=email,
            phone=phone,
            raw_text=raw_text,
            skills=skills_list,
            certifications=certs_list,
            total_experience_years=exp_years,
            roles=roles,
            education=education,
            projects=[],  # can extract from career description if parsed
            github="https://github.com/anonymized" if redrob_signals.get("github_activity_score", -1) >= 0 else None,
            linkedin="https://linkedin.com/in/anonymized" if redrob_signals.get("linkedin_connected") else None,
            portfolio=None,
            domain=profile.get("current_industry"),
            notes=None,
            referral_status="none",
            priority="medium",
            expected_ctc=expected_ctc,
            notice_period_days=notice_period_days,
            availability=availability,
            redrob_signals=redrob_signals,
            status="parsed"
        )
        session.add(candidate)
        return True

    def _normalize_skill_name(self, name: str) -> str:
        mapping = {
            "java 17": "Java",
            "springboot": "Spring Boot",
            "spring boot": "Spring Boot",
            "restful apis": "REST API",
            "rest api": "REST API",
            "mysql": "MySQL",
            "junit5": "JUnit",
            "github": "Git",
            "git hub": "Git",
            "git": "Git",
            "react.js": "React",
            "reactjs": "React",
            "node.js": "Node.js",
            "nodejs": "Node.js",
            "aws": "AWS",
            "gcp": "GCP"
        }
        key = name.lower().replace(" ", "").replace("_", "").replace("-", "")
        return mapping.get(key, name.strip())
