"""
Counties API router for BDC Web Application.

This module contains API endpoints for fetching county-related data.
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


@router.get("/counties", response_model=List[Dict[str, Any]])
async def get_counties(
    state_name: str = Query(..., description="Name of the state to get counties for"),
    db: Session = Depends(get_db)
):
    """
    Get counties for a specific state.
    
    Args:
        state_name: Name of the state
        db: Database session dependency
        
    Returns:
        List[Dict[str, Any]]: List of counties with their details
        
    Raises:
        HTTPException: If database query fails
    """
    try:
        # First get state abbreviation
        state_query = text("""
            SELECT 
                state_abbr::text AS state_abbr,
                state_code::text AS state_code
            FROM bdc_schema_dev.dim_states_detail 
            WHERE state_name::text ILIKE :q
               OR state_abbr::text ILIKE :q
        """)
        
        state_result = db.execute(state_query, {"q": state_name})
        state_row = state_result.fetchone()
        
        if not state_row:
            raise HTTPException(status_code=404, detail=f"State '{state_name}' not found")
        
        state_abbr = state_row.state_abbr
        
        # Fetch counties from bdc_schema_dev.dim_county_details
        # Optimized query to avoid subquery and use direct join
        county_query = text("""
            SELECT 
                c.county_name,
                c.geo_id as fips_code,
                c.state_fips,
                c.county_fips
            FROM bdc_schema_dev.dim_county_details c
            INNER JOIN bdc_schema_dev.dim_states_detail s 
                ON c.state_fips = s.state_code
            WHERE s.state_abbr::text = :state_abbr
            ORDER BY c.county_name
        """)
        
        result = db.execute(county_query, {"state_abbr": state_abbr})
        counties = []
        
        # Add "All" option first
        counties.append({
            "county": "All",
            "fips_code": "ALL",
            "state_fips": state_row.state_code,
            "county_fips": None
        })
        
        for row in result:
            counties.append({
                "county": row.county_name,
                "fips_code": row.fips_code,
                "state_fips": row.state_fips,
                "county_fips": row.county_fips
            })
        
        logger.info(f"Fetched {len(counties)} counties for state: {state_name}")
        return counties
        
    except Exception as e:
        logger.error(f"Error fetching counties for state {state_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch counties for {state_name}")


@router.get("/counties/{county_name}/info")
async def get_county_info(
    county_name: str,
    state_name: str = Query(..., description="Name of the state"),
    db: Session = Depends(get_db)
):
    """
    Get detailed information for a specific county.
    
    Args:
        county_name: Name of the county
        state_name: Name of the state
        db: Database session dependency
        
    Returns:
        Dict[str, Any]: County information
        
    Raises:
        HTTPException: If county not found or database error
    """
    try:
        # TODO: Implement county info fetching logic
        logger.info(f"Fetching info for county: {county_name} in state: {state_name}")
        
        # Placeholder response
        return {
            "county_name": county_name,
            "state_name": state_name,
            "fips_code": "01001",
            "description": f"Information for {county_name}, {state_name}"
        }
        
    except Exception as e:
        logger.error(f"Error fetching county info for {county_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch county info for {county_name}")


@router.get("/counties/search")
async def search_counties(
    state_name: str = Query(..., description="Name of the state"),
    search_term: str = Query(..., description="Search term for county names"),
    db: Session = Depends(get_db)
):
    """
    Search counties by name within a state.
    
    Args:
        state_name: Name of the state
        search_term: Search term for county names
        db: Database session dependency
        
    Returns:
        List[Dict[str, Any]]: List of matching counties
        
    Raises:
        HTTPException: If database query fails
    """
    try:
        # TODO: Implement county search logic
        logger.info(f"Searching counties in {state_name} with term: {search_term}")
        
        # Placeholder response
        return [
            {"county": f"Matching County 1", "fips_code": "01001"},
            {"county": f"Matching County 2", "fips_code": "01002"},
        ]
        
    except Exception as e:
        logger.error(f"Error searching counties: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to search counties")
