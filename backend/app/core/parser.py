import re
import os
from typing import List, Dict, Any, Tuple
from datetime import datetime

try:
    import pdfplumber
except ImportError:
    pdfplumber = None


# Common technical skills to search for in text
COMMON_SKILLS = [
    # Programming Languages
    "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust", "ruby", "php", "swift", "kotlin", "scala",
    # Frontend
    "react", "vue", "angular", "nextjs", "svelte", "html", "css", "tailwind", "bootstrap", "jquery",
    # Backend / Frameworks
    "fastapi", "flask", "django", "express", "nestjs", "spring boot", "node", "laravel", "rails",
    # Machine Learning / Data Science
    "pytorch", "tensorflow", "keras", "scikit-learn", "xgboost", "pandas", "numpy", "spacy", "nltk", "huggingface",
    "opencv", "keras", "jupyter", "matplotlib", "seaborn", "scipy", "sql", "nosql",
    # Databases
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "sqlite", "mariadb", "cassandra", "dynamodb",
    # Cloud & DevOps
    "aws", "gcp", "azure", "kubernetes", "docker", "terraform", "ansible", "jenkins", "git", "ci/cd", "github", "gitlab",
    # Concepts
    "machine learning", "deep learning", "nlp", "computer vision", "system design", "microservices", "agile", "scrum",
    "project management", "data engineering", "devops", "cloud computing"
]

# Common certifications
KNOWN_CERTS = [
    "aws certified solutions architect", "aws certified developer", "aws certified sysops", "cka",
    "certified kubernetes administrator", "tensorflow developer", "pmp", "project management professional",
    "comptia security+", "cism", "cissp"
]

def extract_text_from_pdf(file_path: str) -> str:
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
    except Exception as e:
        print(f"Error parsing PDF {file_path}: {e}")
        # Fallback: try raw read in case it's a plain text file pretending to be pdf or similar
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except:
            pass
    return text

def parse_candidate_name(text: str) -> str:
    # Usually name is in the first few lines. Let's look for the first non-empty line
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if not lines:
        return "Unknown Candidate"
    
    # Avoid picking up email or phone as name
    for line in lines[:3]:
        if "@" not in line and not any(char.isdigit() for char in line) and len(line.split()) <= 4:
            return line
    return lines[0][:50]

def parse_contact_info(text: str) -> Tuple[str, str]:
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    email = email_match.group(0) if email_match else ""
    
    phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', text)
    phone = phone_match.group(0) if phone_match else ""
    
    return email, phone

def extract_skills_and_certs(text: str) -> Tuple[List[str], List[str]]:
    text_lower = text.lower()
    skills = []
    certs = []
    
    for skill in COMMON_SKILLS:
        # Match as whole word to avoid partial matching (e.g., 'go' inside 'google')
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            skills.append(skill)
            
    for cert in KNOWN_CERTS:
        pattern = r'\b' + re.escape(cert) + r'\b'
        if re.search(pattern, text_lower):
            certs.append(cert)
            
    return skills, certs

def calculate_duration_months(start_str: str, end_str: str) -> int:
    months_map = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
        "january": 1, "february": 2, "march": 3, "april": 4, "june": 6,
        "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12
    }
    
    def parse_date(date_str: str) -> datetime:
        date_str = date_str.lower().strip()
        if "present" in date_str or "current" in date_str:
            return datetime.now()
        
        # Try "Month YYYY"
        parts = date_str.split()
        if len(parts) == 2:
            m_str, y_str = parts
            month = months_map.get(m_str, 1)
            try:
                year = int(y_str)
                return datetime(year, month, 1)
            except:
                pass
                
        # Try just "YYYY"
        if len(parts) == 1:
            try:
                year = int(parts[0])
                return datetime(year, 1, 1)
            except:
                pass
                
        # Try YYYY-MM
        try:
            return datetime.strptime(date_str, "%Y-%m")
        except:
            pass
            
        return datetime.now()

    start_dt = parse_date(start_str)
    end_dt = parse_date(end_str)
    
    diff_months = (end_dt.year - start_dt.year) * 12 + (end_dt.month - start_dt.month)
    return max(1, diff_months)

def parse_experience_timeline(text: str) -> Tuple[List[Dict[str, Any]], float]:
    roles = []
    total_months = 0
    
    # Matching Month YYYY - Month YYYY or Month YYYY - Present or YYYY - YYYY
    date_regex = r'\b(?:(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2})[-/\s]*)?(\d{4})\s*(?:\-|to|–|—|until)\s*(?:(?:(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2})[-/\s]*)?(\d{4})|(present|current))\b'
    
    matches = list(re.finditer(date_regex, text, re.IGNORECASE))
    
    if not matches:
        return [], 0.0
        
    for i, match in enumerate(matches):
        start_month = match.group(1) or ""
        start_year = match.group(2)
        end_month = match.group(3) or ""
        end_year = match.group(4) or ""
        present = match.group(5) or ""
        
        # Format date strings
        start_str = f"{start_month} {start_year}".strip()
        if present:
            end_str = present
        else:
            end_str = f"{end_month} {end_year}".strip()
            
        # Calculate duration
        months = calculate_duration_months(start_str, end_str)
        total_months += months
        
        # Extract surrounding context for title/company/skills
        start_idx = max(0, match.start() - 100)
        end_idx = min(len(text), match.end() + 200)
        context = text[start_idx:end_idx]
        
        # Try to infer title (capitalized words before dates)
        lines_before = text[start_idx:match.start()].split("\n")
        title = "Software Engineer" # Default
        if lines_before:
            last_line = lines_before[-1].strip()
            if last_line and len(last_line) < 60:
                title = last_line
            elif len(lines_before) > 1:
                last_line2 = lines_before[-2].strip()
                if last_line2 and len(last_line2) < 60:
                    title = last_line2
                    
        # Clean title from common delimiters
        title = re.sub(r'[|,\-–•]', '', title).strip()
        
        # Find skills used in this role context
        skills_used, _ = extract_skills_and_certs(context)
        
        roles.append({
            "title": title[:50] if title else "Developer",
            "company": "Company",
            "duration_months": months,
            "skills_used": list(set(skills_used)),
            "description": context.replace("\n", " ").strip()[:200]
        })

        
    total_years = round(total_months / 12.0, 1)
    return roles, total_years

def parse_resume(file_path: str) -> Dict[str, Any]:
    text = extract_text_from_pdf(file_path)
    if not text:
        text = "No text extracted."
        
    name = parse_candidate_name(text)
    email, phone = parse_contact_info(text)
    skills, certs = extract_skills_and_certs(text)
    roles, total_years = parse_experience_timeline(text)
    
    # If timeline extraction was sparse, let's guarantee some structure
    if not roles and skills:
        roles = [{
            "title": "Software Engineer",
            "company": "Enterprise",
            "duration_months": int(total_years * 12) if total_years > 0 else 24,
            "skills_used": skills[:5],
            "description": "General experience in developer stack."
        }]
        if total_years == 0.0:
            total_years = 2.0
            
    parsed_profile = {
        "name": name,
        "email": email,
        "phone": phone,
        "skills": list(set(skills)),
        "total_experience_years": total_years,
        "roles": roles,
        "education": [], # Can extend
        "certifications": list(set(certs))
    }
    
    return {
        "name": name,
        "raw_text": text,
        "parsed_profile": parsed_profile,
        "total_experience_years": total_years
    }

def parse_job_description(text: str) -> Dict[str, Any]:
    skills, certs = extract_skills_and_certs(text)
    
    # Extract years of experience requirement
    # Look for "X+ years", "X years", "X-Y years"
    exp_match = re.search(r'(\d+)\s*\+?\s*years?', text, re.IGNORECASE)
    preferred_years = float(exp_match.group(1)) if exp_match else 3.0
    
    # Infer title
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    title = lines[0][:100] if lines else "Job Description"
    
    # Determine critical vs preferred skills
    # Simple heuristic: top 50% are critical, rest are preferred
    required_skills = []
    for skill in list(set(skills)):
        # If it is in the first half of the JD text, make it higher weight
        is_early = text.lower().find(skill) < (len(text) * 0.5)
        weight = 1.0 if is_early else 0.6
        critical = is_early
        required_skills.append({
            "skill": skill,
            "weight": weight,
            "critical": critical
        })
        
    return {
        "title": title,
        "raw_text": text,
        "required_skills": required_skills,
        "preferred_years": preferred_years
    }
