"""
Main FastAPI application entry point.

This module initializes the FastAPI application with all necessary middleware,
CORS configuration, and API routes.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager
import time
import logging
from typing import List

from app.config import settings
from app.api.v1 import states, counties, fields, export
from app.middleware.logging import LoggingMiddleware
from app.middleware.security import SecurityMiddleware

# Configure logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL))
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    
    Handles startup and shutdown events for the FastAPI application.
    """
    # Startup
    logger.info("Starting BDC Web Application...")
    logger.info(f"Environment: {settings.FLASK_ENV}")
    logger.info(f"Debug mode: {settings.DEBUG}")
    logger.info(f"Database host: {settings.DB_HOST}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down BDC Web Application...")


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        FastAPI: Configured FastAPI application instance
    """
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version="1.0.0",
        description="BDC Web Application API for data management and export",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        lifespan=lifespan
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
    
    # Add trusted host middleware for security
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"] if settings.DEBUG else ["localhost", "127.0.0.1"]
    )
    
    # Add custom middleware
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(SecurityMiddleware)
    
    # Include API routers
    app.include_router(states.router, prefix=settings.API_V1_STR, tags=["states"])
    app.include_router(counties.router, prefix=settings.API_V1_STR, tags=["counties"])
    app.include_router(fields.router, prefix=settings.API_V1_STR, tags=["fields"])
    app.include_router(export.router, prefix=settings.API_V1_STR, tags=["export"])
    
    return app


# Create the application instance
app = create_app()


@app.get("/")
async def root():
    """
    Root endpoint for health check and API information.
    
    Returns:
        dict: API information and status
    """
    return {
        "message": "BDC Web Application API",
        "version": "1.0.0",
        "status": "healthy",
        "docs": "/docs" if settings.DEBUG else "Not available in production"
    }


@app.get("/healthz")
async def health_check():
    """
    Health check endpoint for monitoring and load balancers.
    
    Returns:
        dict: Health status information
    """
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "1.0.0"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for unhandled exceptions.
    
    Args:
        request: FastAPI request object
        exc: Exception that occurred
        
    Returns:
        dict: Error response
    """
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return {
        "error": "Internal server error",
        "message": "An unexpected error occurred",
        "status_code": 500
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
