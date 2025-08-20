#!/usr/bin/env python3
"""
Startup script for BDC Web Application Backend.

This script starts the FastAPI development server with proper configuration.
"""

import uvicorn
import os
import sys
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from app.config import settings

if __name__ == "__main__":
    print("Starting BDC Web Application Backend...")
    print(f"Environment: {settings.FLASK_ENV}")
    print(f"Debug mode: {settings.DEBUG}")
    print(f"Database host: {settings.DB_HOST}")
    print(f"API docs available at: http://localhost:8000/docs")
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True
    )
