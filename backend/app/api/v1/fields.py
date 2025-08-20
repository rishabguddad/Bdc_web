"""
Fields API router for BDC Web Application.

This module contains API endpoints for fetching field-related data including
raw fields from state tables and additional fields.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Dict, Any
import logging

from app.database import get_db

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter()


@router.get("/fields/raw", response_model=List[Dict[str, Any]])
async def get_raw_fields(
    state_name: str = Query(..., description="Name of the state to get raw fields for"),
    db: Session = Depends(get_db)
):
    """
    Get raw fields (table columns) for a specific state's main table.
    
    Args:
        state_name: Name of the state
        db: Database session dependency
        
    Returns:
        List[Dict[str, Any]]: List of raw fields with their details
        
    Raises:
        HTTPException: If database query fails
    """
    try:
        # First get state abbreviation
        state_query = text("""
            SELECT state_abbr::text AS state_abbr 
            FROM bdc_schema_dev.dim_states_detail 
            WHERE state_name::text ILIKE :q 
               OR state_abbr::text ILIKE :q
        """)
        
        state_result = db.execute(state_query, {"q": state_name})
        state_row = state_result.fetchone()
        
        if not state_row:
            raise HTTPException(status_code=404, detail=f"State '{state_name}' not found")
        
        state_abbr = state_row.state_abbr
        table_name = f"bdc_{state_abbr.lower()}"
        
        # Get column information from the state's BDC table
        column_query = text("""
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default,
                character_maximum_length
            FROM information_schema.columns 
            WHERE table_schema = 'bdc_schema_dev' 
            AND table_name = :table_name
            AND column_name NOT IN ('bsl_status', 'pk_id')  -- Exclude these columns
            ORDER BY ordinal_position
        """)
        
        result = db.execute(column_query, {"table_name": table_name})
        fields = []
        
        for row in result:
            fields.append({
                "field_name": row.column_name,
                "data_type": row.data_type,
                "is_nullable": row.is_nullable == "YES",
                "default_value": row.column_default,
                "max_length": row.character_maximum_length,
                "description": f"Column from {table_name} table"
            })
        
        logger.info(f"Fetched {len(fields)} raw fields for state: {state_name} (table: {table_name})")
        return fields
        
    except Exception as e:
        logger.error(f"Error fetching raw fields for state {state_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch raw fields for {state_name}")


@router.get("/fields/additional", response_model=List[Dict[str, Any]])
async def get_additional_fields(db: Session = Depends(get_db)):
    """
    Get additional fields from the bdc_web_add_fields table.
    
    Args:
        db: Database session dependency
        
    Returns:
        List[Dict[str, Any]]: List of additional fields
        
    Raises:
        HTTPException: If database query fails
    """
    try:
        # Fetch additional fields from bdc_schema_dev.bdc_web_add_fields
        query = text("""
            SELECT 
                add_attributes::text AS add_attributes
            FROM bdc_schema_dev.bdc_web_add_fields 
            ORDER BY add_attributes
        """)
        
        result = db.execute(query)
        fields = []
        for row in result:
            fields.append({
                "field_name": row.add_attributes,
                "description": f"Additional field: {row.add_attributes}"
            })
        
        logger.info(f"Fetched {len(fields)} additional fields from database")
        return fields
        
    except Exception as e:
        logger.error(f"Error fetching additional fields: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch additional fields")


@router.get("/fields/search")
async def search_fields(
    field_type: str = Query(..., description="Type of fields to search (raw or additional)"),
    state_name: str = Query(None, description="Name of the state (required for raw fields)"),
    search_term: str = Query(..., description="Search term for field names"),
    db: Session = Depends(get_db)
):
    """
    Search fields by name.
    
    Args:
        field_type: Type of fields to search (raw or additional)
        state_name: Name of the state (required for raw fields)
        search_term: Search term for field names
        db: Database session dependency
        
    Returns:
        List[Dict[str, Any]]: List of matching fields
        
    Raises:
        HTTPException: If database query fails
    """
    try:
        # TODO: Implement field search logic
        logger.info(f"Searching {field_type} fields with term: {search_term}")
        
        if field_type == "raw" and not state_name:
            raise HTTPException(status_code=400, detail="State name is required for raw field search")
        
        # Placeholder response
        return [
            {"field_name": f"Matching {field_type} field 1", "description": "Description 1"},
            {"field_name": f"Matching {field_type} field 2", "description": "Description 2"},
        ]
        
    except Exception as e:
        logger.error(f"Error searching fields: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to search fields")


@router.get("/fields/sample-values")
async def get_sample_values(
    field_name: str = Query(..., description="Name of the field"),
    state_name: str = Query(..., description="Name of the state"),
    limit: int = Query(10, description="Number of sample values to return"),
    db: Session = Depends(get_db)
):
    """
    Get sample values for a specific field.
    
    Args:
        field_name: Name of the field
        state_name: Name of the state
        limit: Number of sample values to return
        db: Database session dependency
        
    Returns:
        List[Any]: List of sample values
        
    Raises:
        HTTPException: If database query fails
    """
    try:
        # TODO: Implement sample values fetching logic
        logger.info(f"Fetching sample values for field: {field_name} in state: {state_name}")
        
        # Placeholder response
        return [
            "Sample Value 1",
            "Sample Value 2",
            "Sample Value 3",
            # Add more sample values as needed
        ]
        
    except Exception as e:
        logger.error(f"Error fetching sample values for field {field_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch sample values for {field_name}")
