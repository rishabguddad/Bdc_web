"""
States API router for BDC Web Application.

This module contains API endpoints for fetching state-related data.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Dict, Any
import logging

from app.database import get_db

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter()


@router.get("/states", response_model=List[Dict[str, Any]])
async def get_states(db: Session = Depends(get_db)):
    """
    Get all states from the database.
    
    Args:
        db: Database session dependency
        
    Returns:
        List[Dict[str, Any]]: List of states with their details
        
    Raises:
        HTTPException: If database query fails
    """
    try:
        # Fetch states from bdc_schema_dev.dim_states_detail
        query = text("""
            SELECT 
                state_name,
                state_code,
                state_abbr
            FROM bdc_schema_dev.dim_states_detail 
            ORDER BY state_name
        """)
        
        result = db.execute(query)
        states = []
        
        for row in result:
            states.append({
                "state_name": row.state_name,
                "state_code": row.state_code,
                "state_abbr": row.state_abbr
            })
        
        logger.info(f"Fetched {len(states)} states from database")
        return states
        
    except Exception as e:
        logger.error(f"Error fetching states: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch states")


@router.get("/states/{state_name}/info")
async def get_state_info(state_name: str, db: Session = Depends(get_db)):
    """
    Get detailed information for a specific state.
    
    Args:
        state_name: Name of the state
        db: Database session dependency
        
    Returns:
        Dict[str, Any]: State information
        
    Raises:
        HTTPException: If state not found or database error
    """
    try:
        # TODO: Implement state info fetching logic
        logger.info(f"Fetching info for state: {state_name}")
        
        # Placeholder response
        return {
            "state_name": state_name,
            "state_code": "XX",
            "description": f"Information for {state_name}"
        }
        
    except Exception as e:
        logger.error(f"Error fetching state info for {state_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch state info for {state_name}")
