"""
Database utility functions for BDC Web Application.

This module contains utility functions for database operations.
"""

from sqlalchemy import text, inspect
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
import logging

# Configure logging
logger = logging.getLogger(__name__)


def get_table_columns(db: Session, schema: str, table_name: str) -> List[Dict[str, Any]]:
    """
    Get column information for a specific table.
    
    Args:
        db: Database session
        schema: Database schema name
        table_name: Table name
        
    Returns:
        List[Dict[str, Any]]: List of column information
    """
    try:
        # Query to get column information
        query = text("""
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default,
                character_maximum_length
            FROM information_schema.columns 
            WHERE table_schema = :schema 
            AND table_name = :table_name
            ORDER BY ordinal_position
        """)
        
        result = db.execute(query, {"schema": schema, "table_name": table_name})
        columns = []
        
        for row in result:
            columns.append({
                "field_name": row.column_name,
                "data_type": row.data_type,
                "is_nullable": row.is_nullable == "YES",
                "default_value": row.column_default,
                "max_length": row.character_maximum_length
            })
        
        return columns
        
    except Exception as e:
        logger.error(f"Error getting table columns for {schema}.{table_name}: {str(e)}")
        return []


def table_exists(db: Session, schema: str, table_name: str) -> bool:
    """
    Check if a table exists in the database.
    
    Args:
        db: Database session
        schema: Database schema name
        table_name: Table name
        
    Returns:
        bool: True if table exists, False otherwise
    """
    try:
        query = text("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = :schema 
                AND table_name = :table_name
            )
        """)
        
        result = db.execute(query, {"schema": schema, "table_name": table_name})
        return result.scalar()
        
    except Exception as e:
        logger.error(f"Error checking if table exists {schema}.{table_name}: {str(e)}")
        return False


def get_state_table_name(state_abbr: str) -> str:
    """
    Get the table name for a state's BDC data.
    
    Args:
        state_abbr: State abbreviation (e.g., 'AL', 'FL')
        
    Returns:
        str: Table name (e.g., 'bdc_al', 'bdc_fl')
    """
    return f"bdc_{state_abbr.lower()}"


def get_state_abbreviation(db: Session, state_name: str) -> Optional[str]:
    """
    Get state abbreviation from state name.
    
    Args:
        db: Database session
        state_name: Full state name
        
    Returns:
        Optional[str]: State abbreviation or None if not found
    """
    try:
        query = text("""
            SELECT state_abbr 
            FROM bdc_schema_dev.dim_states_detail 
            WHERE LOWER(state_name) = LOWER(:state_name)
        """)
        
        result = db.execute(query, {"state_name": state_name})
        row = result.fetchone()
        
        return row.state_abbr if row else None
        
    except Exception as e:
        logger.error(f"Error getting state abbreviation for {state_name}: {str(e)}")
        return None


def normalize_county_name(county_name: str) -> str:
    """
    Normalize county name for comparison.
    
    Args:
        county_name: County name to normalize
        
    Returns:
        str: Normalized county name
    """
    import unicodedata
    
    # Convert to lowercase and remove accents
    normalized = unicodedata.normalize('NFD', county_name.lower())
    normalized = ''.join(c for c in normalized if unicodedata.category(c) != 'Mn')
    
    # Remove extra whitespace
    normalized = ' '.join(normalized.split())
    
    return normalized


def get_county_fips_code(db: Session, state_name: str, county_name: str) -> Optional[str]:
    """
    Get FIPS code for a county.
    
    Args:
        db: Database session
        state_name: State name
        county_name: County name
        
    Returns:
        Optional[str]: FIPS code or None if not found
    """
    try:
        query = text("""
            SELECT geo_id 
            FROM bdc_schema_dev.dim_county_details 
            WHERE state_fips = (
                SELECT state_code 
                FROM bdc_schema_dev.dim_states_detail 
                WHERE LOWER(state_name) = LOWER(:state_name)
            )
        """)
        
        result = db.execute(query, {"state_name": state_name})
        counties = result.fetchall()
        
        # Normalize county name for comparison
        normalized_county = normalize_county_name(county_name)
        
        for row in counties:
            if normalize_county_name(row.county_name) == normalized_county:
                return row.geo_id
        
        return None
        
    except Exception as e:
        logger.error(f"Error getting FIPS code for {county_name}, {state_name}: {str(e)}")
        return None


def log_database_query(db: Session, query: str, params: Optional[Dict[str, Any]] = None) -> None:
    """
    Log database query for auditing purposes.
    
    Args:
        db: Database session
        query: SQL query
        params: Query parameters
    """
    try:
        # Get current session information
        session_query = text("""
            SELECT 
                current_database() AS dbname, 
                pg_backend_pid() AS pid, 
                current_user AS username
        """)
        
        session_result = db.execute(session_query)
        session_info = session_result.fetchone()
        
        # Log the query (in production, this would go to a logging table)
        logger.info(f"Database query executed - DB: {session_info.dbname}, "
                   f"PID: {session_info.pid}, User: {session_info.username}")
        
    except Exception as e:
        logger.error(f"Error logging database query: {str(e)}")
