"""
app/parsers/resume_parser.py – Resume / CV Parser interface.

Phase 2: Defines the public interface only.
Phase 3: Implement parse() using pdfplumber, python-docx, regex timeline
         extraction, and skill detection from the ontology vocabulary.
"""

from __future__ import annotations

import logging

from app.schemas.candidate import ParsedCandidateProfile

logger = logging.getLogger(__name__)


class ResumeParser:
    """
    Responsible for converting raw resume text (from PDF / DOCX / TXT)
    into a fully structured ParsedCandidateProfile.

    Planned Phase 3 implementation:
        - PDF text extraction (pdfplumber) and DOCX extraction (python-docx)
        - Chronological timeline reconstruction using date regex
        - Multi-format date normalisation
        - Skill detection via ontology vocabulary lookups
        - Certification recognition and skill inference
        - Contact information extraction (name, email, phone)
        - Recency tagging: marks skills used in the last 12/24 months
    """

    def parse(self, raw_text: str) -> ParsedCandidateProfile:
        """
        Parses raw resume text and returns a structured candidate profile.

        Args:
            raw_text: Full text content of the resume.

        Returns:
            ParsedCandidateProfile with skills, roles, experience years, etc.

        Raises:
            ParsingError: If no parsable content is found.
        """
        import re
        from datetime import datetime

        # Basic cleaning of raw text
        text = raw_text.replace("\r", "\n").strip()

        # 1. Email extraction
        email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text)
        email = email_match.group(0) if email_match else None

        # 2. Phone extraction
        phone_match = re.search(r"\(?\+?\d{1,3}\)?[ -]?\(?\d{2,4}\)?[ -]?\d{3,4}[ -]?\d{4}", text)
        phone = phone_match.group(0) if phone_match else None

        # 3. Name extraction (First line or standard name pattern)
        name = "Unknown Candidate"
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if lines:
            # Check if first line matches a name pattern (usually 2-3 words, no numbers)
            first_line = lines[0]
            if len(first_line.split()) <= 4 and not re.search(r"\d", first_line):
                name = first_line

        # 4. Skill detection & normalization
        skill_map = {
            "java": "Java",
            "java 17": "Java",
            "springboot": "Spring Boot",
            "spring boot": "Spring Boot",
            "restful apis": "REST API",
            "rest api": "REST API",
            "rest apis": "REST API",
            "microservices": "Microservices",
            "docker": "Docker",
            "jenkins": "Jenkins",
            "kafka": "Kafka",
            "activemq": "ActiveMQ",
            "splunk": "Splunk",
            "mysql": "MySQL",
            "junit": "JUnit",
            "junit5": "JUnit",
            "git": "Git",
            "github": "Git",
            "spring security": "Spring Security",
            "hibernate": "Hibernate",
            "aws": "AWS",
            "php": "PHP",
            "python": "Python",
            "c#": "C#",
            "kubernetes": "Kubernetes",
            "docker swarm": "Docker Swarm",
            "gcp": "GCP",
            "azure": "Azure",
            "react": "React",
            "reactjs": "React",
            "react.js": "React",
            "node.js": "Node.js",
            "nodejs": "Node.js",
            "sql": "SQL"
        }

        found_skills = set()
        for key, display_val in skill_map.items():
            pattern = r"\b" + re.escape(key) + r"\b"
            # Special check for C# or other symbols
            if key == "c#":
                pattern = r"c#"
            if re.search(pattern, text, re.IGNORECASE):
                found_skills.add(display_val)

        # 5. Certifications (heuristic)
        certifications = []
        cert_pattern = re.compile(r"(certif\w*|certified|aws\s+certified|gcp\s+certified|oracle\s+certified)", re.IGNORECASE)
        for line in text.splitlines():
            if cert_pattern.search(line):
                # Clean up line and add to certifications
                clean_line = re.sub(r"^[•\-\*\s]+", "", line).strip()
                if len(clean_line) < 100:
                    certifications.append(clean_line)

        # 6. Experience Years Calculation
        # Look for month/year ranges like "Jan 2020 - Dec 2022" or "01/2020 - Present"
        months_map = {
            "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
            "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
            "january": 1, "february": 2, "march": 3, "april": 4, "june": 6,
            "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12
        }

        # Regex to find: (Month/Num) (Year) to/Present (Month/Num) (Year)
        date_pattern = re.compile(
            r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2})[/\s]+(\d{4})\s*(?:-|–|to)\s*(present|current|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2}(?:[/\s]+\d{4})?)",
            re.IGNORECASE
        )

        total_months = 0
        matches = list(date_pattern.finditer(text))
        
        for m in matches:
            try:
                start_m_str = m.group(1).lower()
                start_y = int(m.group(2))
                end_str = m.group(3).lower()

                # Parse start month
                if start_m_str.isdigit():
                    start_m = int(start_m_str)
                else:
                    start_m = months_map.get(start_m_str, 1)

                # Parse end month and year
                if "present" in end_str or "current" in end_str:
                    now = datetime.now()
                    end_m = now.month
                    end_y = now.year
                else:
                    # Search for year in end string
                    year_match = re.search(r"\d{4}", end_str)
                    if year_match:
                        end_y = int(year_match.group(0))
                        # Search for month before or after the year
                        month_str_match = re.search(r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b", end_str, re.IGNORECASE)
                        if month_str_match:
                            end_m = months_map.get(month_str_match.group(1).lower(), 1)
                        else:
                            digit_match = re.search(r"\b(\d{1,2})\b", end_str)
                            end_m = int(digit_match.group(1)) if digit_match else 1
                    else:
                        end_y = start_y
                        end_m = start_m

                duration = (end_y - start_y) * 12 + (end_m - start_m)
                if 0 < duration < 240:  # Avoid unrealistic ranges
                    total_months += duration
            except Exception as ex:
                logger.warning(f"Error parsing date match: {ex}")

        # Compute total years, default to 0.0 if not found
        total_years = round(total_months / 12.0, 1) if total_months > 0 else 0.0

        # Heuristic for default experience if no dates found but experience mentions
        if total_years == 0.0:
            exp_mention = re.search(r"(\d+(?:\.\d+)?)\s*(?:years?|yrs?)\s+(?:of\s+)?experience", text, re.IGNORECASE)
            if exp_mention:
                total_years = float(exp_mention.group(1))

        profile = ParsedCandidateProfile(
            name=name,
            email=email,
            skills=list(found_skills),
            certifications=list(set(certifications)),
            total_experience_years=total_years,
            roles=[]
        )
        return profile
