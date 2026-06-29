import os
import json
from app.core.parser import parse_resume, parse_job_description
from app.core.vector_index import LocalVectorStore
from app.core.scoring import calculate_hybrid_score

def run_verification():
    mocks_dir = os.path.join(os.path.dirname(__file__), "data", "mocks")
    
    # Paths
    jd_path = os.path.join(mocks_dir, "mock_jd_ml_engineer.txt")
    john_path = os.path.join(mocks_dir, "mock_resume_john_doe.txt")
    jane_path = os.path.join(mocks_dir, "mock_resume_jane_smith.txt")
    bob_path = os.path.join(mocks_dir, "mock_resume_bob_johnson.txt")
    
    # 1. Parse JD
    with open(jd_path, "r", encoding="utf-8") as f:
        jd_text = f.read()
    job_desc = parse_job_description(jd_text)
    job_desc["id"] = "job_test_1"
    
    print("--- JOB INTENT UNDERSTANDING ---")
    print(f"Title: {job_desc['title']}")
    print(f"Required Experience: {job_desc['preferred_years']} years")
    print("Extracted Skills and Weights:")
    for skill_item in job_desc["required_skills"]:
        print(f"  - {skill_item['skill']}: weight={skill_item['weight']}, critical={skill_item['critical']}")
    print("\n")
    
    # 2. Parse candidates
    candidates = []
    vector_store = LocalVectorStore()
    vector_store.clear()
    
    for idx, (name, path) in enumerate([("John Doe", john_path), ("Jane Smith", jane_path), ("Bob Johnson", bob_path)]):
        parsed = parse_resume(path)
        cand_id = f"cand_test_{idx+1}"
        candidate = {
            "id": cand_id,
            "name": name,
            "raw_text": parsed["raw_text"],
            "parsed_profile": parsed["parsed_profile"],
            "total_experience_years": parsed["total_experience_years"]
        }
        candidates.append(candidate)
        vector_store.add_candidate(cand_id, parsed["raw_text"])
        
    print("--- CANDIDATE MATCHER RESULTS ---")
    
    # 3. Match candidates
    results = []
    for cand in candidates:
        res = calculate_hybrid_score(job_desc, cand, vector_store)
        results.append(res)
        
    # Rank candidates by score
    results.sort(key=lambda x: x["total_score"], reverse=True)
    
    for rank, res in enumerate(results):
        print(f"Rank {rank+1}: {res['name']}")
        print(f"  Score: {res['total_score']}/100")
        print(f"  Breakdown:")
        print(f"    - Semantic Sim: {res['breakdown']['semantic_similarity_score']}")
        print(f"    - Ontology Skills: {res['breakdown']['ontology_skills_score']}")
        print(f"    - Experience Depth: {res['breakdown']['experience_depth_score']}")
        print(f"    - Domain Experience: {res['breakdown']['domain_experience_score']}")
        print(f"  Missing Critical Skills: {res['missing_critical_skills']}")
        print(f"  Explanations:")
        for exp in res["explanations"]:
            print(f"    * {exp}")
        print("-" * 50)

if __name__ == "__main__":
    run_verification()
