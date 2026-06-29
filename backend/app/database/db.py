import sqlite3
import os
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "app.db")

def get_db_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create jobs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        raw_text TEXT NOT NULL,
        required_skills TEXT NOT NULL, -- JSON string
        preferred_years REAL NOT NULL,
        created_at TEXT NOT NULL
    )
    """)
    
    # Create candidates table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS candidates (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        raw_text TEXT NOT NULL,
        parsed_profile TEXT NOT NULL, -- JSON string
        total_experience_years REAL NOT NULL,
        created_at TEXT NOT NULL
    )
    """)
    
    # Create match_results table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS match_results (
        id TEXT PRIMARY KEY,
        job_id TEXT NOT NULL,
        candidate_id TEXT NOT NULL,
        total_score REAL NOT NULL,
        score_breakdown TEXT NOT NULL, -- JSON string
        confidence_score REAL NOT NULL,
        explanations TEXT NOT NULL, -- JSON string
        matched_at TEXT NOT NULL,
        FOREIGN KEY (job_id) REFERENCES jobs (id),
        FOREIGN KEY (candidate_id) REFERENCES candidates (id)
    )
    """)
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Application database initialized successfully.")
