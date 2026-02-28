"""
Run the FastAPI backend with port from .env (project root).
Usage: python run.py  (or from backend/: python run.py)
"""
import os
from pathlib import Path

from dotenv import load_dotenv
import uvicorn

# Load .env from project root (parent of backend/)
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

PORT = int(os.getenv("BACKEND_PORT", "2222"))
HOST = os.getenv("BACKEND_HOST", "0.0.0.0")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=HOST,
        port=PORT,
        reload=True,
    )
