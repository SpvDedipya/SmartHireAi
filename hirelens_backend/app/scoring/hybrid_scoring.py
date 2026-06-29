"""
app/scoring/hybrid_scoring.py – Hybrid Scoring Engine interface.

Phase 2: Defines the scoring contract only.
Phase 3: Implement all four scoring pillars using the formula:

    S_total = w_sem · S_sem + w_ont · S_ont + w_exp · S_exp + w_dom · S_dom

where:
    S_sem  = cosine similarity from FAISS (semantic understanding)
    S_ont  = ontology-adjusted skill overlap (transferable skills)
    S_exp  = experience depth + recency decay
    S_dom  = domain context overlap
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from app.schemas.match import MatchWeights, ScoreBreakdown

logger = logging.getLogger(__name__)


class HybridScoringEngine:
    """
    Calculates the weighted hybrid recruitment match score for one
    candidate against one job description.
    """

    def __init__(self):
        # Local ontology vocabulary for skill matching and synonym expansion
        self.ontology = {
            "spring boot": {"spring", "java", "backend", "hibernate", "microservices"},
            "spring": {"spring boot", "java", "backend"},
            "java": {"spring boot", "spring", "backend", "hibernate"},
            "kafka": {"messaging", "event driven", "pub/sub", "queue", "activemq"},
            "activemq": {"messaging", "queue", "jms", "kafka"},
            "messaging": {"kafka", "activemq", "pub/sub", "queue"},
            "docker": {"devops", "container", "kubernetes", "docker swarm"},
            "kubernetes": {"devops", "container", "docker", "docker swarm"},
            "docker swarm": {"devops", "container", "docker", "kubernetes"},
            "jenkins": {"devops", "ci/cd", "github actions"},
            "github actions": {"devops", "ci/cd", "jenkins"},
            "billing": {"payments", "fintech"},
            "payments": {"billing", "fintech"},
            "fintech": {"billing", "payments"},
            "mysql": {"sql", "database", "rdbms", "postgresql"},
            "postgresql": {"sql", "database", "rdbms", "mysql"},
            "sql": {"mysql", "postgresql", "database"},
            "junit": {"testing", "junit5", "unit testing"},
            "junit5": {"testing", "junit", "unit testing"},
            "github": {"git", "version control"},
            "git": {"github", "version control"},
            "rest api": {"restful apis", "apis", "backend", "rest"},
            "restful apis": {"rest api", "apis", "backend", "rest"},
            "microservices": {"backend", "spring boot", "apis"}
        }

    def score(
        self,
        job: Dict[str, Any],
        candidate: Dict[str, Any],
        weights: MatchWeights,
    ) -> Dict[str, Any]:
        """
        Computes the hybrid score for one candidate.
        """
        # Normalize weights
        w_sem = weights.semantic
        w_ont = weights.ontology
        w_exp = weights.experience
        w_dom = weights.domain
        
        total_w = w_sem + w_ont + w_exp + w_dom
        if total_w > 0:
            w_sem /= total_w
            w_ont /= total_w
            w_exp /= total_w
            w_dom /= total_w
        else:
            w_sem, w_ont, w_exp, w_dom = 0.3, 0.4, 0.2, 0.1

        # Extract Job Required Skills
        job_skills_criterion = job.get("required_skills") or []
        job_skills = [c.get("skill") for c in job_skills_criterion if c.get("skill")]
        
        # Extract Candidate Skills
        candidate_skills = candidate.get("skills") or []
        candidate_skills_lower = [s.lower() for s in candidate_skills]

        # ── Pillar 1: Semantic Similarity (S_sem) ──
        # Cosine similarity using TF-IDF token vectors as fallback if embedding model is not yet loaded.
        s_sem = self._calculate_semantic_similarity(job.get("raw_text", ""), candidate.get("raw_text", ""))

        # ── Pillar 2: Ontology Skills Score (S_ont) ──
        s_ont = 0.0
        matched_skills = []
        missing_critical_skills = []
        explanations = []

        if job_skills:
            total_skill_score = 0.0
            for crit in job_skills_criterion:
                skill_name = crit.get("skill")
                skill_lower = skill_name.lower()
                
                # Check direct match
                if skill_lower in candidate_skills_lower:
                    total_skill_score += 1.0
                    matched_skills.append(skill_name)
                else:
                    # Check ontology synonym / parent match
                    related = self.ontology.get(skill_lower, set())
                    found_related = False
                    for rel in related:
                        if rel in candidate_skills_lower:
                            total_skill_score += 0.8  # Partial match weight
                            matched_skills.append(f"{skill_name} (via {rel.title()})")
                            found_related = True
                            break
                    if not found_related:
                        if crit.get("critical", False):
                            missing_critical_skills.append(skill_name)

            s_ont = total_skill_score / len(job_skills)
        else:
            s_ont = 1.0

        # ── Pillar 3: Experience Depth (S_exp) ──
        cand_exp = float(candidate.get("total_experience_years") or 0.0)
        req_exp = float(job.get("preferred_years") or 0.0)
        
        if req_exp > 0:
            s_exp = min(cand_exp / req_exp, 1.2)  # Cap at 1.2x of required
            # Re-scale to 0-1 range
            s_exp = min(s_exp / 1.2, 1.0)
        else:
            s_exp = 1.0

        # ── Pillar 4: Domain Experience (S_dom) ──
        s_dom = 0.0
        job_domains = job.get("domain_focus") or []
        if isinstance(job_domains, str):
            # Comma-separated
            job_domains = [d.strip() for d in job_domains.split(",") if d.strip()]
        
        candidate_domain = candidate.get("domain")
        if job_domains:
            if candidate_domain and any(d.lower() in candidate_domain.lower() for d in job_domains):
                s_dom = 1.0
            else:
                # Token overlap in resume raw text for domains
                overlap_count = sum(1 for d in job_domains if d.lower() in candidate.get("raw_text", "").lower())
                s_dom = min(overlap_count / len(job_domains), 1.0)
        else:
            s_dom = 1.0

        # ── Calculate Final Total Score ──
        total_score = (w_sem * s_sem + w_ont * s_ont + w_exp * s_exp + w_dom * s_dom) * 100.0
        total_score = max(min(total_score, 100.0), 0.0)

        # ── Generate Explanations ──
        if matched_skills:
            explanations.append(f"Strong match for skills: {', '.join(matched_skills[:5])}.")
        if missing_critical_skills:
            explanations.append(f"Missing critical skills: {', '.join(missing_critical_skills[:5])}.")
        else:
            explanations.append("Contains all critical skills required for the role.")

        explanations.append(
            f"Experience: Candidate has {cand_exp} years vs. Preferred {req_exp} years."
        )
        if s_dom > 0.7:
            explanations.append(f"Domain alignment is strong ({candidate_domain or 'Matched via content'}).")
        
        # Format breakdown
        breakdown = ScoreBreakdown(
            semantic_similarity=round(s_sem * 100.0, 1),
            ontology_skills=round(s_ont * 100.0, 1),
            experience_depth=round(s_exp * 100.0, 1),
            domain_experience=round(s_dom * 100.0, 1),
        )

        # Print similarity scores for debug logging
        logger.info(f"Candidate: {candidate.get('name')} | Semantic: {s_sem:.2f} | Ontology: {s_ont:.2f} | Exp: {s_exp:.2f} | Dom: {s_dom:.2f} | Total: {total_score:.2f}%")

        return {
            "total_score": round(total_score, 1),
            "breakdown": breakdown,
            "confidence_score": round(0.85 + (s_ont * 0.15), 2),
            "explanations": explanations,
            "missing_critical_skills": missing_critical_skills,
        }

    def _calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """Token-based cosine similarity as a robust fallback."""
        if not text1 or not text2:
            return 0.0
            
        import re
        from collections import Counter
        import math

        def get_tokens(text):
            return re.findall(r"\w+", text.lower())

        words1 = get_tokens(text1)
        words2 = get_tokens(text2)
        
        c1 = Counter(words1)
        c2 = Counter(words2)
        
        intersection = set(c1.keys()) & set(c2.keys())
        numerator = sum(c1[x] * c2[x] for x in intersection)
        
        sum1 = sum(c1[x]**2 for x in c1.keys())
        sum2 = sum(c2[x]**2 for x in c2.keys())
        denominator = math.sqrt(sum1) * math.sqrt(sum2)
        
        if not denominator:
            return 0.0
        return float(numerator) / denominator
