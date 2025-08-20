"""
Database connection and session management.

This module handles database connections using SQLAlchemy 2.x with connection pooling
and provides session management for the application.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
import logging
from contextlib import contextmanager
from typing import Generator

from app.config import settings

# Configure logging
logger = logging.getLogger(__name__)

# Create SQLAlchemy engine with optimized connection pooling for read-heavy workload
engine = create_engine(
    settings.database_url,
    poolclass=QueuePool,
    pool_size=20,  # Increased for better concurrency
    max_overflow=30,  # Increased for peak loads
    pool_pre_ping=True,  # Validate connections before use
    pool_recycle=1800,  # Recycle connections every 30 minutes
    pool_timeout=30,  # Wait up to 30 seconds for available connection
    echo=settings.DEBUG,  # Log SQL queries in debug mode
    # Set read-only transaction mode
    connect_args={
        "options": "-c default_transaction_read_only=on"
    }
)

# Create session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Create base class for models
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency to get database session with read-only access.
    
    Yields:
        Session: Database session instance
        
    Note:
        This function is used as a FastAPI dependency to provide
        read-only database sessions to API endpoints.
    """
    db = SessionLocal()
    try:
        # Set read-only mode for this session
        db.execute(text("SET default_transaction_read_only = on"))
        yield db
    except Exception as e:
        logger.error(f"Database session error: {str(e)}")
        # No rollback needed for read-only operations
        raise
    finally:
        db.close()


@contextmanager
def get_db_context() -> Generator[Session, None, None]:
    """
    Context manager for database sessions with read-only access.
    
    Yields:
        Session: Database session instance
        
    Example:
        with get_db_context() as db:
            result = db.execute(text("SELECT * FROM table"))
    """
    db = SessionLocal()
    try:
        # Set read-only mode for this session
        db.execute(text("SET default_transaction_read_only = on"))
        yield db
        # No commit needed for read-only operations
    except Exception as e:
        logger.error(f"Database context error: {str(e)}")
        # No rollback needed for read-only operations
        raise
    finally:
        db.close()


def test_database_connection() -> bool:
    """
    Test database connection and log status.
    
    Returns:
        bool: True if connection successful, False otherwise
    """
    try:
        with get_db_context() as db:
            result = db.execute(text("SELECT 1"))
            result.fetchone()
            logger.info("Database connection test successful")
            return True
    except Exception as e:
        logger.error(f"Database connection test failed: {str(e)}")
        return False


def get_database_info() -> dict:
    """
    Get database information for monitoring.
    
    Returns:
        dict: Database information including version and connection status
    """
    try:
        with get_db_context() as db:
            # Get PostgreSQL version
            version_result = db.execute(text("SELECT version()"))
            version = version_result.fetchone()[0]
            
            # Get current database name
            db_name_result = db.execute(text("SELECT current_database()"))
            db_name = db_name_result.fetchone()[0]
            
            # Get current user
            user_result = db.execute(text("SELECT current_user"))
            user = user_result.fetchone()[0]
            
            return {
                "status": "connected",
                "version": version,
                "database": db_name,
                "user": user,
                "host": settings.DB_HOST,
                "port": settings.DB_PORT
            }
    except Exception as e:
        logger.error(f"Failed to get database info: {str(e)}")
        return {
            "status": "error",
            "error": str(e)
        }


# Initialize database connection on module import
if test_database_connection():
    logger.info("Database connection established successfully")
else:
    logger.error("Failed to establish database connection")
