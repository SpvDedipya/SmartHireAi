import sqlite3
import os

def seed_db():
    db_path = os.path.join(os.path.dirname(__file__), "ontology.db")
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Table for skill relationships
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS skills_ontology (
        skill_a TEXT,
        skill_b TEXT,
        relationship TEXT,
        weight REAL,
        PRIMARY KEY (skill_a, skill_b)
    )
    """)
    
    # Table for certifications
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS certifications_ontology (
        certification TEXT,
        implied_skill TEXT,
        weight REAL,
        PRIMARY KEY (certification, implied_skill)
    )
    """)
    
    # Clear existing data
    cursor.execute("DELETE FROM skills_ontology")
    cursor.execute("DELETE FROM certifications_ontology")
    
    # Core framework similarities and synonyms
    relationships = [
        # Frontend Stacks
        ("react", "vue", "sibling_framework", 0.80),
        ("react", "angular", "sibling_framework", 0.70),
        ("vue", "angular", "sibling_framework", 0.70),
        ("typescript", "javascript", "transitive_superset", 0.90),
        ("nextjs", "react", "framework_dependency", 0.95),
        ("svelte", "react", "sibling_framework", 0.75),
        
        # Backend Stacks
        ("fastapi", "flask", "sibling_framework", 0.80),
        ("fastapi", "django", "sibling_framework", 0.70),
        ("flask", "django", "sibling_framework", 0.70),
        ("express", "nestjs", "sibling_framework", 0.80),
        ("node", "express", "runtime_dependency", 0.90),
        ("spring boot", "django", "sibling_framework", 0.65),
        
        # Machine Learning / AI
        ("pytorch", "tensorflow", "sibling_framework", 0.85),
        ("pytorch", "keras", "sibling_framework", 0.75),
        ("tensorflow", "keras", "framework_dependency", 0.90),
        ("scikit-learn", "xgboost", "sibling_library", 0.80),
        ("pandas", "numpy", "sibling_library", 0.85),
        ("spacy", "nltk", "sibling_library", 0.80),
        ("huggingface", "pytorch", "framework_dependency", 0.90),
        
        # Cloud & DevOps
        ("aws", "gcp", "sibling_cloud", 0.80),
        ("aws", "azure", "sibling_cloud", 0.80),
        ("gcp", "azure", "sibling_cloud", 0.80),
        ("kubernetes", "docker", "orchestration_dependency", 0.80),
        ("terraform", "ansible", "iac_sibling", 0.75),
        
        # Databases
        ("postgresql", "mysql", "relational_db", 0.85),
        ("postgresql", "sqlite", "relational_db", 0.70),
        ("mongodb", "redis", "nosql_db", 0.65),
        ("elasticsearch", "solr", "search_engine", 0.85),
    ]
    
    # Standardize skills to lowercase for case-insensitive matches
    formatted_relationships = []
    seen = set()
    for sa, sb, rel, wt in relationships:
        sa_l, sb_l = sa.lower(), sb.lower()
        if (sa_l, sb_l) not in seen:
            formatted_relationships.append((sa_l, sb_l, rel, wt))
            seen.add((sa_l, sb_l))
        # Add symmetric relationship if not exists
        if (sb_l, sa_l) not in seen:
            formatted_relationships.append((sb_l, sa_l, rel, wt))
            seen.add((sb_l, sa_l))
            
    cursor.executemany(
        "INSERT INTO skills_ontology (skill_a, skill_b, relationship, weight) VALUES (?, ?, ?, ?)",
        formatted_relationships
    )
    
    # Certification skill inferences (certifications standardized to lowercase)
    certs = [
        ("aws certified solutions architect", "aws", 1.0),
        ("aws certified solutions architect", "cloud computing", 0.8),
        ("aws certified solutions architect", "system design", 0.8),
        ("cka", "kubernetes", 1.0),
        ("cka", "docker", 0.8),
        ("cka", "devops", 0.8),
        ("certified kubernetes administrator", "kubernetes", 1.0),
        ("certified kubernetes administrator", "docker", 0.8),
        ("certified kubernetes administrator", "devops", 0.8),
        ("tensorflow developer", "tensorflow", 1.0),
        ("tensorflow developer", "deep learning", 0.9),
        ("tensorflow developer", "machine learning", 0.9),
        ("pmp", "project management", 1.0),
        ("pmp", "agile", 0.7),
    ]
    
    formatted_certs = []
    for cert, skill, wt in certs:
        formatted_certs.append((cert.lower(), skill.lower(), wt))
        
    cursor.executemany(
        "INSERT INTO certifications_ontology (certification, implied_skill, weight) VALUES (?, ?, ?)",
        formatted_certs
    )
    
    conn.commit()
    conn.close()
    print(f"Ontology database seeded successfully at {db_path}")

if __name__ == "__main__":
    seed_db()
