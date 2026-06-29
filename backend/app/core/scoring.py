import re
from typing import Dict, Any, List
from app.core.ontology import expand_candidate_skills, get_skill_similarity


def calculate_hybrid_score(
    job_desc: Dict[str, Any],
    candidate: Dict[str, Any],
    vector_store: Any,
    weights: Dict[str, float] = None
) -> Dict[str, Any]:
    """
    Computes a hybrid recruitment match score for a candidate against a job description.
    Returns the total score, a breakdown of component scores, confidence, and explanatory text.
    """
    if weights is None:
        weights = {
            "semantic": 0.3,
            "ontology": 0.4,
            "experience": 0.2,
            "domain": 0.1
        }
        
    candidate_id = candidate["id"]
    parsed_profile = candidate["parsed_profile"]
    jd_skills = job_desc["required_skills"] # List of Dicts: {"skill": str, "weight": float, "critical": bool}
    jd_years = job_desc.get("preferred_years", 3.0)
    jd_text = job_desc["raw_text"]
    
    explanations = []
    missing_critical_skills = []
    
    # ----------------------------------------------------
    # 1. SEMANTIC SIMILARITY SCORE (S_sem)
    # ----------------------------------------------------
    # Query vector store and filter for chunks belonging to this candidate
    search_results = vector_store.search(jd_text, top_k=20)
    cand_chunks = [res for res in search_results if res["candidate_id"] == candidate_id]
    
    if cand_chunks:
        # Take the maximum similarity score of any chunk
        s_sem = max(chunk["score"] for chunk in cand_chunks)
    else:
        # Default fallback: Jaccard similarity of words
        jd_words = set(jd_text.lower().split())
        cand_words = set(candidate["raw_text"].lower().split())
        if jd_words:
            overlap = len(jd_words.intersection(cand_words))
            s_sem = (overlap / len(jd_words)) * 100
        else:
            s_sem = 50.0
            
    explanations.append(f"Semantic Alignment: Resume matches job intent with a semantic overlap of {s_sem:.1f}%.")

    # ----------------------------------------------------
    # 2. ONTOLOGY SKILLS SCORE (S_ont)
    # ----------------------------------------------------
    cand_skills_raw = parsed_profile.get("skills", [])
    cand_certs = parsed_profile.get("certifications", [])
    
    # Expand candidates skills using certifications
    cand_skills_map = expand_candidate_skills(cand_skills_raw, cand_certs)
    
    total_jd_weight = 0.0
    matched_jd_weight = 0.0
    
    direct_matches = []
    ontology_matches = []
    
    for item in jd_skills:
        req_skill = item["skill"].lower().strip()
        req_weight = item.get("weight", 1.0)
        critical = item.get("critical", False)
        
        total_jd_weight += req_weight
        
        # Check direct match
        if req_skill in cand_skills_map:
            match_factor = cand_skills_map[req_skill] # Usually 1.0, or certification weight
            matched_jd_weight += match_factor * req_weight
            direct_matches.append(item["skill"])
        else:
            # Check ontology similarity mapping
            best_sim = 0.0
            best_match_skill = ""
            for cand_skill in cand_skills_map.keys():
                sim = get_skill_similarity(req_skill, cand_skill)
                if sim > best_sim:
                    best_sim = sim
                    best_match_skill = cand_skill
            
            if best_sim > 0.0:
                matched_jd_weight += best_sim * req_weight
                ontology_matches.append((item["skill"], best_match_skill, best_sim))
            else:
                if critical:
                    missing_critical_skills.append(item["skill"])
                    
    if total_jd_weight > 0:
        s_ont = (matched_jd_weight / total_jd_weight) * 100
    else:
        s_ont = 100.0
        
    # Formulate skill explanations
    if direct_matches:
        explanations.append(f"Direct Skills Match: Confirmed matching skills for {', '.join(direct_matches[:6])}.")
    if ontology_matches:
        for req, cand, sim in ontology_matches[:4]:
            explanations.append(
                f"Transferable Skill Inference: Lacks '{req}' but has '{cand}' which maps as a {sim*100:.0f}% transferable equivalent."
            )
    if missing_critical_skills:
        explanations.append(f"Gap Analysis: Missing critical required skills: {', '.join(missing_critical_skills)}.")
    
    # ----------------------------------------------------
    # 3. EXPERIENCE DEPTH & RECENCY SCORE (S_exp)
    # ----------------------------------------------------
    cand_years = parsed_profile.get("total_experience_years", 0.0)
    exp_ratio = min(1.0, cand_years / jd_years) if jd_years > 0 else 1.0
    
    # Calculate recency penalty
    # Find active roles & chronological ordering
    roles = parsed_profile.get("roles", [])
    recency_factor = 1.0
    
    if roles:
        # Check if the critical skills are present in recent roles
        # A simple check: if a skill is in critical list, is it used in the most recent job?
        recent_role_skills = [s.lower() for s in roles[0].get("skills_used", [])]
        
        # If the candidate has critical required skills, but none are in the current role, apply small penalty
        critical_reqs = [item["skill"].lower() for item in jd_skills if item.get("critical", False)]
        if critical_reqs:
            has_any_recent = any(req in recent_role_skills for req in critical_reqs)
            if not has_any_recent:
                # Skills might be older
                recency_factor = 0.90
                explanations.append("Recency Warning: Required critical skills were not identified in the most recent job role.")
                
    s_exp = exp_ratio * 100 * recency_factor
    explanations.append(f"Experience Depth: Candidate has {cand_years:.1f} years of experience vs {jd_years} years requested.")

    # ----------------------------------------------------
    # 4. DOMAIN EXPERIENCE SCORE (S_dom)
    # ----------------------------------------------------
    # Check if candidate description/roles contain keywords from job title/description
    jd_tokens = set(re.findall(r'\b\w{3,}\b', jd_text.lower()))
    cand_roles_text = " ".join([
        (r.get("title", "") + " " + r.get("description", ""))
        for r in roles
    ]).lower()
    
    cand_tokens = set(re.findall(r'\b\w{3,}\b', cand_roles_text))
    
    # Remove common stop words from jd_tokens
    stop_words = {"and", "the", "for", "with", "this", "that", "from", "software", "engineer", "developer", "development"}
    domain_jd_tokens = jd_tokens - stop_words
    
    if domain_jd_tokens:
        domain_overlap = len(domain_jd_tokens.intersection(cand_tokens))
        s_dom = min(1.0, (domain_overlap / 15.0)) * 100 # capped overlap threshold
    else:
        s_dom = 50.0
        
    if s_dom > 60:
        explanations.append(f"Domain Expertise: Demonstrates relevant domain/industry context through previous projects.")
        
    # ----------------------------------------------------
    # 5. HYBRID SCORE ACCUMULATION
    # ----------------------------------------------------
    s_total = (
        weights["semantic"] * s_sem +
        weights["ontology"] * s_ont +
        weights["experience"] * s_exp +
        weights["domain"] * s_dom
    )
    
    # Confidence score adjusts based on depth of profile data
    confidence = 1.0
    if cand_years == 0 or not cand_skills_raw:
        confidence = 0.5
    elif len(roles) < 2:
        confidence = 0.8
        
    return {
        "candidate_id": candidate_id,
        "name": candidate["name"],
        "total_score": round(s_total, 1),
        "breakdown": {
            "semantic_similarity_score": round(s_sem, 1),
            "ontology_skills_score": round(s_ont, 1),
            "experience_depth_score": round(s_exp, 1),
            "domain_experience_score": round(s_dom, 1)
        },
        "confidence_score": round(confidence, 2),
        "explanations": explanations,
        "missing_critical_skills": missing_critical_skills
    }
