"""
app/parsers/jd_parser.py – Job Description Parser interface.

Phase 2: Defines the public interface only.
Phase 3: Implement parse() using regex, spaCy NER, and ontology expansion
         to extract structured hiring intent from raw JD text.
"""

from __future__ import annotations

import logging
from typing import List

from app.schemas.job import ParsedJobIntent, SkillCriterion

logger = logging.getLogger(__name__)


class JDParser:
    """
    Responsible for understanding the true hiring intent from raw job
    description text.

    Planned Phase 3 implementation:
        - Named entity recognition for skill extraction
        - Seniority inference (Junior / Mid / Senior / Lead)
        - Domain classification (ML, Backend, DevOps, Data Engineering …)
        - Ontology expansion (e.g. "PyTorch" → also tag "Deep Learning")
        - Criticality classification: required vs. preferred skills
    """

    def parse(self, raw_text: str) -> ParsedJobIntent:
        """
        Parses a raw JD string and returns a structured ParsedJobIntent.

        Args:
            raw_text: The full unprocessed job description text.

        Returns:
            ParsedJobIntent with skills, experience, seniority, domain.

        Raises:
            ParsingError: If text is unprocessable.
        """
        import re
        
        # 1. Experience matching (e.g. 5+ years, 3 years, etc.)
        preferred_years = 0.0
        exp_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:\+|to\s+\d+)?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+experience)?", raw_text, re.IGNORECASE)
        if exp_match:
            preferred_years = float(exp_match.group(1))

        # 2. Seniority detection
        seniority = None
        if re.search(r"\b(senior|sr\b)", raw_text, re.IGNORECASE):
            seniority = "Senior"
        elif re.search(r"\b(lead|principal|staff|head|vp)\b", raw_text, re.IGNORECASE):
            seniority = "Lead"
        elif re.search(r"\b(junior|jr\b|entry|associate)\b", raw_text, re.IGNORECASE):
            seniority = "Junior"
        else:
            seniority = "Mid"

        # 3. Domain detection
        domain_focus = []
        domain_keywords = {
            "Machine Learning": ["ml", "machine learning", "deep learning", "nlp", "computer vision", "pytorch", "tensorflow"],
            "Backend": ["backend", "java", "spring boot", "python", "php", "rest api", "apis", "microservices", "sql", "databases"],
            "Frontend": ["frontend", "react", "angular", "vue", "html", "css", "javascript", "typescript"],
            "DevOps": ["devops", "ci/cd", "jenkins", "docker", "kubernetes", "aws", "gcp", "azure", "cloud", "pipelines"],
            "Data Engineering": ["data engineer", "data engineering", "spark", "hadoop", "airflow", "etl", "snowflake"]
        }
        for domain, keywords in domain_keywords.items():
            for kw in keywords:
                if re.search(r"\b" + re.escape(kw) + r"\b", raw_text, re.IGNORECASE):
                    domain_focus.append(domain)
                    break

        # 4. Required skill extraction
        skill_keywords = [
            "java", "spring boot", "rest api", "microservices", "docker", "kubernetes", "kafka", 
            "activemq", "splunk", "mysql", "postgresql", "git", "jenkins", "junit", "hibernate", 
            "aws", "php", "python", "javascript", "typescript", "react", "c#", "sql"
        ]
        
        required_skills = []
        for kw in skill_keywords:
            pattern = re.compile(r"\b" + re.escape(kw) + r"\b", re.IGNORECASE)
            if pattern.search(raw_text):
                # Normalize skill name
                display_name = kw.title()
                if kw == "spring boot":
                    display_name = "Spring Boot"
                elif kw == "rest api":
                    display_name = "REST API"
                elif kw == "activemq":
                    display_name = "ActiveMQ"
                elif kw == "mysql":
                    display_name = "MySQL"
                elif kw == "postgresql":
                    display_name = "PostgreSQL"
                elif kw == "junit":
                    display_name = "JUnit"
                elif kw == "aws":
                    display_name = "AWS"
                elif kw == "php":
                    display_name = "PHP"
                elif kw == "sql":
                    display_name = "SQL"

                required_skills.append(
                    SkillCriterion(
                        skill=display_name,
                        weight=1.0,
                        critical=True
                    )
                )

        return ParsedJobIntent(
            required_skills=required_skills,
            preferred_years=preferred_years,
            seniority=seniority,
            domain_focus=domain_focus,
        )
