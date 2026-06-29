from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import os
import json
import uuid
from datetime import datetime

from app.database.db import get_db_connection, init_db
from app.core.parser import parse_resume, parse_job_description
from app.core.vector_index import LocalVectorStore
from app.core.scoring import calculate_hybrid_score

app = FastAPI(title="SmartHire AI API", version="1.0.0")

# Enable CORS for React Frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Vector Store Singleton
vector_store = LocalVectorStore()

@app.on_event("startup")
def startup_event():
    # Initialize DB tables
    init_db()
    
    # Reload existing candidates into FAISS index
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, raw_text FROM candidates")
    rows = cursor.fetchall()
    conn.close()
    
    vector_store.clear()
    for row in rows:
        vector_store.add_candidate(row["id"], row["raw_text"])
        
    print(f"Server started. Loaded and indexed {len(rows)} candidates.")

# --- JOB DESCRIPTION ENDPOINTS ---

@app.post("/api/jobs")
async def create_job(
    title: Optional[str] = Form(None),
    raw_text: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None)
):
    text_content = ""
    if file:
        # Save temp file to parse
        temp_dir = os.path.join(os.getcwd(), "temp")
        os.makedirs(temp_dir, exist_ok=True)
        temp_path = os.path.join(temp_dir, f"temp_{uuid.uuid4()}_{file.filename}")
        
        try:
            with open(temp_path, "wb") as f:
                content = await file.read()
                f.write(content)
            
            # Extract text
            from app.core.parser import extract_text_from_pdf
            if file.filename.endswith(".pdf"):
                text_content = extract_text_from_pdf(temp_path)
            else:
                # Text files
                with open(temp_path, "r", encoding="utf-8", errors="ignore") as tf:
                    text_content = tf.read()
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    elif raw_text:
        text_content = raw_text
    else:
        raise HTTPException(status_code=400, detail="Either raw_text or file must be provided.")
        
    if not text_content.strip():
        raise HTTPException(status_code=400, detail="No readable text found in input.")

    parsed_jd = parse_job_description(text_content)
    if title:
        parsed_jd["title"] = title
        
    job_id = f"job_{uuid.uuid4().hex[:8]}"
    
    # Store in database
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO jobs (id, title, raw_text, required_skills, preferred_years, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            job_id,
            parsed_jd["title"],
            text_content,
            json.dumps(parsed_jd["required_skills"]),
            parsed_jd["preferred_years"],
            datetime.now().isoformat()
        )
    )
    conn.commit()
    conn.close()
    
    return {
        "job_id": job_id,
        "title": parsed_jd["title"],
        "parsed_intent": parsed_jd
    }

@app.get("/api/jobs")
def get_jobs():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, preferred_years, created_at FROM jobs ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Job not found.")
        
    job_data = dict(row)
    job_data["required_skills"] = json.loads(job_data["required_skills"])
    return job_data

# --- CANDIDATE ENDPOINTS ---

@app.post("/api/candidates")
async def upload_candidate(file: UploadFile = File(...)):
    if not file.filename.endswith((".pdf", ".txt")):
        raise HTTPException(status_code=400, detail="Only PDF and TXT files are supported.")
        
    temp_dir = os.path.join(os.getcwd(), "temp")
    os.makedirs(temp_dir, exist_ok=True)
    temp_path = os.path.join(temp_dir, f"temp_{uuid.uuid4()}_{file.filename}")
    
    try:
        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)
            
        parsed = parse_resume(temp_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Parsing error: {str(e)}")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
            
    candidate_id = f"cand_{uuid.uuid4().hex[:8]}"
    
    # Save to SQLite
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO candidates (id, name, raw_text, parsed_profile, total_experience_years, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            candidate_id,
            parsed["name"],
            parsed["raw_text"],
            json.dumps(parsed["parsed_profile"]),
            parsed["total_experience_years"],
            datetime.now().isoformat()
        )
    )
    conn.commit()
    conn.close()
    
    # Index in FAISS
    vector_store.add_candidate(candidate_id, parsed["raw_text"])
    
    return {
        "candidate_id": candidate_id,
        "name": parsed["name"],
        "parsed_profile": parsed["parsed_profile"]
    }

@app.get("/api/candidates")
def get_candidates():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, total_experience_years, created_at, parsed_profile FROM candidates ORDER BY name ASC")
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        item = dict(r)
        item["parsed_profile"] = json.loads(item["parsed_profile"])
        results.append(item)
    return results

# --- MATCHING & RANKING ENDPOINTS ---

@app.post("/api/jobs/{job_id}/match")
def match_candidates(job_id: str, custom_weights: Optional[dict] = None):
    # Fetch job description
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    job_row = cursor.fetchone()
    
    if not job_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Job description not found.")
        
    job_desc = dict(job_row)
    job_desc["required_skills"] = json.loads(job_desc["required_skills"])
    
    # Fetch all candidates
    cursor.execute("SELECT * FROM candidates")
    cand_rows = cursor.fetchall()
    conn.close()
    
    if not cand_rows:
        return {"job_id": job_id, "rankings": []}
        
    rankings = []
    for row in cand_rows:
        cand_data = dict(row)
        cand_data["parsed_profile"] = json.loads(cand_data["parsed_profile"])
        
        # Calculate hybrid score
        result = calculate_hybrid_score(
            job_desc=job_desc,
            candidate=cand_data,
            vector_store=vector_store,
            weights=custom_weights
        )
        rankings.append(result)
        
    # Sort candidate rankings by score descending
    rankings.sort(key=lambda x: x["total_score"], reverse=True)
    
    # Optionally save results in database
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Clear old matches for this job
    cursor.execute("DELETE FROM match_results WHERE job_id = ?", (job_id,))
    
    for rank in rankings:
        match_id = f"match_{uuid.uuid4().hex[:8]}"
        cursor.execute(
            """
            INSERT INTO match_results (id, job_id, candidate_id, total_score, score_breakdown, confidence_score, explanations, matched_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                match_id,
                job_id,
                rank["candidate_id"],
                rank["total_score"],
                json.dumps(rank["breakdown"]),
                rank["confidence_score"],
                json.dumps(rank["explanations"]),
                datetime.now().isoformat()
            )
        )
    conn.commit()
    conn.close()
    
    return {
        "job_id": job_id,
        "job_title": job_desc["title"],
        "rankings": rankings
    }

from fastapi.staticfiles import StaticFiles
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="static")
else:
    print(f"Warning: Frontend directory not found at {frontend_dir}")

