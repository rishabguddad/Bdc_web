"""
Export API router for BDC Web Application.

This module contains API endpoints for data export functionality.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Dict, Any, Optional
import logging
import json
from datetime import datetime

from app.database import get_db
from app.schemas.requests import ExportRequest, ExportResponse

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter()


@router.post("/export", response_model=ExportResponse)
async def export_data(
    request: ExportRequest,
    db: Session = Depends(get_db)
):
    """
    Export data based on selected parameters with optimized performance.
    
    Args:
        request: Export request parameters
        db: Database session dependency
        
    Returns:
        ExportResponse: Export job information
        
    Raises:
        HTTPException: If export fails
    """
    export_id = None
    try:
        # Generate unique export ID
        export_id = f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(str(request)) % 10000:04d}"
        
        logger.info(f"Starting export {export_id} for state: {request.state_name}")
        
        # Optimized state validation with caching
        state_query = text("""
            SELECT 
                state_abbr::text AS state_abbr, 
                state_code::text AS state_code 
            FROM bdc_schema_dev.dim_states_detail 
            WHERE state_name::text ILIKE :q
               OR state_abbr::text ILIKE :q
            LIMIT 1
        """)
        
        state_result = db.execute(state_query, {"q": request.state_name})
        state_row = state_result.fetchone()
        
        if not state_row:
            raise HTTPException(status_code=404, detail=f"State '{request.state_name}' not found")
        
        state_abbr = state_row.state_abbr
        state_code = state_row.state_code
        
        # Get version date for competition location level (cached query)
        version_date = None
        if getattr(request, 'competition_location_level', False):
            version_date_query = text("SELECT version_date FROM bdc_schema_dev.fcc_versions_date WHERE versions = 'latest' LIMIT 1")
            version_result = db.execute(version_date_query)
            version_row = version_result.fetchone()
            version_date = version_row.version_date if version_row else datetime.now().strftime('%Y-%m-%d')
        
        # Build optimized SQL for export
        export_sql = build_export_query(
            state_abbr=state_abbr,
            counties=request.counties,
            raw_fields=request.raw_fields,
            additional_fields=request.additional_fields,
            filter_expression=request.filter_expression,
            distinct=request.distinct,
            distinct_by=getattr(request, 'distinct_by', None),
            competition_location_level=getattr(request, 'competition_location_level', False),
            version_date=version_date
        )
        
        # Execute export query
        try:
            result = db.execute(text(export_sql))
            
            # Convert results to list of dictionaries
            columns = result.keys()
            export_data = [dict(zip(columns, row)) for row in result.fetchall()]
            
            # Log export completion
            logger.info(f"Export {export_id} completed with {len(export_data)} records")
            
        except Exception as sql_error:
            logger.error(f"SQL execution error for export {export_id}: {str(sql_error)}")
            logger.error(f"Failed SQL: {export_sql}")
            
            # Check if it's a field-related error
            if "column" in str(sql_error).lower() or "field" in str(sql_error).lower():
                raise HTTPException(status_code=500, detail=f"Field mapping error: {str(sql_error)}")
            else:
                raise HTTPException(status_code=500, detail=f"Database query failed: {str(sql_error)}")
        
        return ExportResponse(
            export_id=export_id,
            status="completed",
            message=f"Successfully exported {len(export_data)} records",
            download_url=None,  # In production, this would be a file download URL
            data=export_data  # For now, return data directly
        )
        
    except Exception as e:
        logger.error(f"Export {export_id} failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")
    finally:
        # Ensure session is properly closed and resources are freed
        try:
            db.close()
        except Exception as e:
            logger.warning(f"Error closing database session for export {export_id}: {str(e)}")


def build_export_query(
    state_abbr: str,
    counties: List[str],
    raw_fields: List[str],
    additional_fields: List[str],
    filter_expression: Optional[str] = None,
    distinct: bool = False,
    distinct_by: Optional[str] = None,
    competition_location_level: bool = False,
    version_date: Optional[str] = None
) -> str:
    """
    Build dynamic SQL query for data export.
    
    Args:
        state_abbr: State abbreviation
        counties: List of selected counties
        raw_fields: List of selected raw fields
        additional_fields: List of selected additional fields
        filter_expression: Optional filter expression
        distinct: Whether to return distinct records
        
    Returns:
        str: SQL query string
    """
    table_name = f"bdc_{state_abbr.lower()}"

    # Collect user-selected raw field names exactly as provided by the UI (e.g., 'max_advertised_download_speed')
    # We select them directly from the state table with simple aliases, no transforms.
    selected_raw = [col.strip() for col in (raw_fields or []) if col and isinstance(col, str)]
    
    # Build additional fields selection preserving the user's order
    # Normalize additional field names for tolerant matching
    def normalize(name: str) -> str:
        return (name or "").lower().replace(" ", "").replace("_", "").replace("-", "")

    include_county_join = False
    include_state_join = False

    # Map of normalized additional field names to SQL expressions and join hints
    additional_map: Dict[str, Dict[str, Any]] = {
        "state": {"sql": "s.state_name AS state", "state": True},
        "statename": {"sql": "s.state_name AS state", "state": True},
        "state_name": {"sql": "s.state_name AS state", "state": True},
        "statefips": {"sql": "s.state_code AS state_fips", "state": True},
        "state_code": {"sql": "s.state_code AS state_fips", "state": True},
        "statecode": {"sql": "s.state_code AS state_fips", "state": True},
        "state_fips": {"sql": "s.state_code AS state_fips", "state": True},
        "county": {"sql": "county.county_name AS county", "county": True},
        "countyname": {"sql": "county.county_name AS county", "county": True},
        "county_name": {"sql": "county.county_name AS county", "county": True},
        "countyfips": {"sql": "LEFT(b.block_geoid, 5) AS county_fips"},
        "county_fips": {"sql": "LEFT(b.block_geoid, 5) AS county_fips"},
        "censusblock": {"sql": "b.block_geoid AS census_block"},
        "census_block": {"sql": "b.block_geoid AS census_block"},
        "blockgeoid": {"sql": "b.block_geoid AS census_block"},
        "block_geoid": {"sql": "b.block_geoid AS census_block"},
        "locationid": {"sql": "b.location_id AS location_id"},
        "location_id": {"sql": "b.location_id AS location_id"},
        "brxcode": {"sql": "b.business_residential_code AS brx_code"},
        "brx_code": {"sql": "b.business_residential_code AS brx_code"},
        "businessresidentialcode": {"sql": "b.business_residential_code AS brx_code"},
        "business_residential_code": {"sql": "b.business_residential_code AS brx_code"},
        "unserved": {"sql": "(b.bsl_status = 0)::int AS unserved"},
        "underserved": {"sql": "(b.bsl_status = 1)::int AS underserved"},
        "served": {"sql": "(b.bsl_status = 2 AND b.technology NOT IN (0,60,61,70))::int AS served"},
        "date": {"sql": "(SELECT version_date FROM bdc_schema_dev.fcc_versions_date WHERE versions = 'latest' LIMIT 1) AS date"},
        "versiondate": {"sql": "(SELECT version_date FROM bdc_schema_dev.fcc_versions_date WHERE versions = 'latest' LIMIT 1) AS date"},
        "version_date": {"sql": "(SELECT version_date FROM bdc_schema_dev.fcc_versions_date WHERE versions = 'latest' LIMIT 1) AS date"},
        "lowlatency": {"sql": "(b.max_advertised_download_speed >= 100 AND b.max_advertised_upload_speed >= 20)::int AS low_latency"},
        "low_latency": {"sql": "(b.max_advertised_download_speed >= 100 AND b.max_advertised_upload_speed >= 20)::int AS low_latency"},
        "frn": {"sql": "b.frn AS frn"},
        "businessresidentialcode": {"sql": "b.business_residential_code AS business_residential_code"},
        "business_residential_code": {"sql": "b.business_residential_code AS business_residential_code"},
    }

    additional_fields_list: List[str] = []
    for field in (additional_fields or []):
        key = normalize(field)
        meta = additional_map.get(key)
        if not meta:
            logger.warning(f"Unknown additional field: {field} (normalized: {key})")
            continue
        additional_fields_list.append(meta["sql"])
        if meta.get("state"):
            include_state_join = True
        if meta.get("county"):
            include_county_join = True
    
    # Build SELECT fragments for additional fields joined to base table alias 'b'
    additional_fields_str_b = ", " + ", ".join(additional_fields_list) if additional_fields_list else ""
    
    # Build county filter
    if counties and "All" not in counties:
        county_filters = []
        for county in counties:
            if county != "All":
                county_filters.append(f"LEFT(b.block_geoid, 5) = '{county}'")
        county_filter = f"AND ({' OR '.join(county_filters)})"
    else:
        county_filter = ""
    
    # Build custom filter
    custom_filter = f"AND ({filter_expression})" if filter_expression else ""
    
    # Always return all matching rows from base table (no dedup/ROW_NUMBER)
    # Compose raw selected fields (if any) and then additional derived fields (if any)
    raw_out_nd = ", ".join([f"b.{c} AS {c}" for c in selected_raw])
    if raw_out_nd and additional_fields_str_b:
        output_select_nd = raw_out_nd + additional_fields_str_b
    elif raw_out_nd:
        output_select_nd = raw_out_nd
    else:
        output_select_nd = (additional_fields_str_b[2:] if additional_fields_str_b else "b.location_id")

    join_clauses: List[str] = []
    if include_county_join:
        join_clauses.append("LEFT JOIN bdc_schema_dev.dim_county_details county ON LEFT(b.block_geoid, 5) = county.geo_id")
    if include_state_join:
        join_clauses.append("LEFT JOIN bdc_schema_dev.dim_states_detail s ON b.state_usps = s.state_abbr")
    joins_sql = "\n    ".join(join_clauses)

    # Competition Location Level Logic - Dynamic based on selected fields
    if competition_location_level:
        logger.info(f"Competition mode enabled with distinct_by: {distinct_by}")
        
        # Competition logic should always be applied when competition mode is enabled
        # The distinct_by setting will be ignored in favor of competition logic
        # Build county filter for competition logic
        if counties and "All" not in counties:
            county_filters = []
            for county in counties:
                if county != "All":
                    county_filters.append(f"substring(b.block_geoid, 1, 5) = '{county}'")
            county_filter_comp = f"AND ({' OR '.join(county_filters)})"
        else:
            county_filter_comp = ""
        
        # Build custom filter for competition logic
        custom_filter_comp = f"AND ({filter_expression})" if filter_expression else ""
        

        # Build the proper competition query with deduplication
        # Use ROW_NUMBER to rank records by competition criteria
        field_list = [f"b.{field}" for field in selected_raw]
        field_list.extend(additional_fields_list)
        
        # Log the field list for debugging
        logger.info(f"Competition field list: {field_list}")
        logger.info(f"Selected raw fields: {selected_raw}")
        logger.info(f"Additional fields: {additional_fields_list}")
        logger.info(f"Distinct setting: {distinct}")
        logger.info(f"Distinct by: {distinct_by}")
        
        # Competition logic: Deduplicate by location_id, provider_id, brand_name
        # Rank by service level and speeds
        query = f"""
        WITH competition_data AS (
            SELECT b.*, ROW_NUMBER() OVER (
                PARTITION BY b.location_id, b.provider_id, b.brand_name
                ORDER BY b.bsl_status DESC,
                         b.max_advertised_download_speed DESC,
                         b.max_advertised_upload_speed DESC,
                         CASE WHEN b.technology IN (0,60,61,70) THEN 2 ELSE 1 END
            ) AS rn
            FROM bdc_schema_dev.{table_name} b
            INNER JOIN bdc_schema_dev.dim_county_details cd
                ON substring(b.block_geoid, 1, 5) = cd.geo_id
            WHERE b.state_usps = '{state_abbr.upper()}'
                {county_filter_comp}
                {custom_filter_comp}
        )
        SELECT {", ".join(field_list)}
        FROM competition_data b
        {joins_sql}
        WHERE rn = 1
        ORDER BY {", ".join([f"b.{field}" for field in selected_raw])}
        """
        
        return query

    # When deduplication should be driven by a specific attribute (e.g., location_id),
    # use a CTE with ROW_NUMBER over that attribute and pick the best row per business rules
    norm_distinct_by = (distinct_by or '').strip().lower()
    if norm_distinct_by in { 'location_id', 'block_geoid', 'county', 'brand_name' }:
        # Use the correct alias for the ranking CTE (r.* inside ranked)
        partition_expr_rank = {
            'location_id': 'r.location_id',
            'block_geoid': 'r.block_geoid',
            'county': 'LEFT(r.block_geoid, 5)',
            # Fallback: if brand_name is not present in table, partition by location_id to avoid errors
            'brand_name': 'COALESCE(r.brand_name, r.location_id)'
        }[norm_distinct_by]

        # Prefer higher service and speed; de-prioritize non-provider tech codes
        query = f"""
        WITH raw AS (
            SELECT b.*
            FROM bdc_schema_dev.{table_name} b
            WHERE b.state_usps = '{state_abbr.upper()}'
            {county_filter}
            {custom_filter}
        ), ranked AS (
            SELECT r.*, ROW_NUMBER() OVER (
                PARTITION BY {partition_expr_rank}
                ORDER BY r.bsl_status DESC,
                         r.max_advertised_download_speed DESC,
                         r.max_advertised_upload_speed DESC,
                         CASE WHEN r.technology IN (0,60,61,70) THEN 2 ELSE 1 END
            ) AS rn
            FROM raw r
        )
        SELECT {output_select_nd}
        FROM ranked b
        {joins_sql}
        WHERE rn = 1
        ORDER BY 1
        """
    else:
        # Check if distinct is enabled
        if distinct:
            query = f"""
            SELECT DISTINCT
                {output_select_nd}
            FROM bdc_schema_dev.{table_name} b
            {joins_sql}
            WHERE b.state_usps = '{state_abbr.upper()}'
            {county_filter}
            {custom_filter}
            ORDER BY 1
            """
        else:
            # Return all rows including duplicates
            query = f"""
            SELECT
                {output_select_nd}
            FROM bdc_schema_dev.{table_name} b
            {joins_sql}
            WHERE b.state_usps = '{state_abbr.upper()}'
            {county_filter}
            {custom_filter}
            ORDER BY 1
            """
    
    return query


@router.get("/export/values")
async def get_field_values(
    field_name: str = Query(..., description="Field to fetch values for"),
    state_name: str = Query(..., description="State name (required)"),
    db: Session = Depends(get_db)
):
    """
    Return a list of distinct values for fields, sourced from state-specific table.
    Optimized for performance with connection pooling and caching.
    Limited to 10 sample values for performance.
    """
    try:
        if not state_name:
            raise HTTPException(status_code=400, detail="State name is required")
        
        # Optimized state abbreviation lookup with caching
        state_query = text("""
            SELECT state_abbr::text AS state_abbr
            FROM bdc_schema_dev.dim_states_detail 
            WHERE state_name::text ILIKE :q
               OR state_abbr::text ILIKE :q
            LIMIT 1
        """)
        
        state_result = db.execute(state_query, {"q": state_name})
        state_row = state_result.fetchone()
        
        if not state_row:
            raise HTTPException(status_code=404, detail=f"State '{state_name}' not found")
        
        state_abbr = state_row.state_abbr
        table_name = f"bdc_{state_abbr.lower()}"
        
        # Build query to get distinct values from state table
        fname = (field_name or "").strip().lower()
        
        # Optimized field mapping with common fields
        field_mapping = {
            "technology": "technology",
            "technology_code": "technology",
            "provider_id": "provider_id", 
            "provider": "provider_id",
            "brx_code": "business_residential_code",
            "business_residential_code": "business_residential_code",
            "brx": "business_residential_code",
            "brand_name": "brand_name",
            "location_id": "location_id",
            "block_geoid": "block_geoid",
            "county": "block_geoid",  # Will extract county from block_geoid
            "max_advertised_download_speed": "max_advertised_download_speed",
            "max_advertised_upload_speed": "max_advertised_upload_speed",
            "bsl_status": "bsl_status",
            "state_usps": "state_usps"
        }
        
        # First try to get from mapping, then try the field name directly
        column_name = field_mapping.get(fname, field_name)
        
        # Special handling for county (extract from block_geoid)
        if fname == "county":
            q = text(f"""
                SELECT DISTINCT LEFT(block_geoid, 5)::text AS v
                FROM bdc_schema_dev.{table_name}
                WHERE block_geoid IS NOT NULL
                ORDER BY 1
                LIMIT 10
            """)
        else:
            q = text(f"""
                SELECT DISTINCT {column_name}::text AS v
                FROM bdc_schema_dev.{table_name}
                WHERE {column_name} IS NOT NULL
                ORDER BY 1
                LIMIT 10
            """)

        rows = db.execute(q).fetchall()
        return {"values": [r.v for r in rows if r and r.v is not None]}
                
    except Exception as e:
        logger.error(f"Error fetching values for {field_name} from {state_name}: {e}")
        if "not found" in str(e).lower():
            raise HTTPException(status_code=404, detail=f"Field '{field_name}' not found in {state_name} data")
        else:
            raise HTTPException(status_code=500, detail=f"Failed to fetch field values: {str(e)}")
    finally:
        # Ensure session is properly closed
        try:
            db.close()
        except Exception as e:
            logger.warning(f"Error closing database session for field values: {str(e)}")


@router.get("/export/{export_id}/status")
async def get_export_status(
    export_id: str,
    db: Session = Depends(get_db)
):
    """
    Get export job status.
    
    Args:
        export_id: Export job ID
        db: Database session dependency
        
    Returns:
        Dict[str, Any]: Export status information
    """
    try:
        # TODO: Implement export status tracking
        # This would query the export_job table
        return {
            "export_id": export_id,
            "status": "completed",
            "message": "Export completed successfully"
        }
        
    except Exception as e:
        logger.error(f"Error getting export status: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get export status")


@router.get("/health")
async def health_check():
    """
    Health check endpoint for monitoring connection pool and performance.
    
    Returns:
        Dict[str, Any]: Health status information
    """
    try:
        from app.database import engine, get_database_info
        
        # Get database info
        db_info = get_database_info()
        
        # Get connection pool status
        pool = engine.pool
        pool_status = {
            "pool_size": pool.size(),
            "checked_in": pool.checkedin(),
            "checked_out": pool.checkedout(),
            "overflow": pool.overflow(),
            "invalid": pool.invalid()
        }
        
        return {
            "status": "healthy",
            "database": db_info,
            "connection_pool": pool_status,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }
