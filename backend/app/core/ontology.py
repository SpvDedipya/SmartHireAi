import sqlite3
import os
from typing import Dict, List, Tuple

ONTOLOGY_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "ontology.db")

def get_skill_similarity(req_skill: str, cand_skill: str) -> float:
    """
    Returns the similarity factor between a required skill and a candidate skill.
    Returns 1.0 if identical. Otherwise queries the ontology DB.
    """
    req_skill = req_skill.lower().strip()
    cand_skill = cand_skill.lower().strip()
    
    if req_skill == cand_skill:
        return 1.0
        
    if not os.path.exists(ONTOLOGY_DB_PATH):
        return 0.0
        
    try:
        conn = sqlite3.connect(ONTOLOGY_DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT weight FROM skills_ontology WHERE skill_a = ? AND skill_b = ?",
            (req_skill, cand_skill)
        )
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return float(row[0])
    except Exception as e:
        print(f"Error querying skills ontology: {e}")
        
    return 0.0

def get_certification_skills(cert_name: str) -> List[Tuple[str, float]]:
    """
    Given a certification, retrieves the implied skills and their corresponding weight weights.
    """
    cert_name = cert_name.lower().strip()
    
    if not os.path.exists(ONTOLOGY_DB_PATH):
        return []
        
    skills = []
    try:
        conn = sqlite3.connect(ONTOLOGY_DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT implied_skill, weight FROM certifications_ontology WHERE certification = ?",
            (cert_name,)
        )
        rows = cursor.fetchall()
        conn.close()
        
        for row in rows:
            skills.append((row[0], float(row[1])))
    except Exception as e:
        print(f"Error querying certifications ontology: {e}")
        
    return skills

def expand_candidate_skills(skills: List[str], certs: List[str]) -> Dict[str, float]:
    """
    Takes candidate raw skills and certifications, and returns a dictionary of
    inferred skills mapping to their confidence weights (1.0 for direct skills,
    and weights specified in certification maps for inferred ones).
    """
    inferred_skills = {s.lower().strip(): 1.0 for s in skills}
    
    for cert in certs:
        implied = get_certification_skills(cert)
        for skill, weight in implied:
            skill_l = skill.lower().strip()
            # Retain the highest weight if skill already present
            inferred_skills[skill_l] = max(inferred_skills.get(skill_l, 0.0), weight)
            
    return inferred_skills
