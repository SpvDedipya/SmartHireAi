import uvicorn
import os

if __name__ == "__main__":
    # Ensure database is initialized before starting
    from app.database.db import init_db
    init_db()
    
    # Run uvicorn server
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
