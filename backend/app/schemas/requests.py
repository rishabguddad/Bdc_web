"""
Request and response schemas for BDC Web Application.

This module contains Pydantic models for API request/response validation.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict
from enum import Enum


class FieldType(str, Enum):
    """Enumeration for field types."""
    RAW = "raw"
    ADDITIONAL = "additional"


class StateResponse(BaseModel):
    """Response model for state data."""
    state_name: str = Field(..., description="Name of the state")
    state_code: str = Field(..., description="State abbreviation code")
    description: Optional[str] = Field(None, description="State description")


class CountyResponse(BaseModel):
    """Response model for county data."""
    county: str = Field(..., description="Name of the county")
    fips_code: str = Field(..., description="FIPS code for the county")
    state_name: Optional[str] = Field(None, description="Name of the state")


class FieldResponse(BaseModel):
    """Response model for field data."""
    field_name: str = Field(..., description="Name of the field")
    data_type: Optional[str] = Field(None, description="Data type of the field")
    description: Optional[str] = Field(None, description="Field description")


class SearchRequest(BaseModel):
    """Request model for search operations."""
    search_term: str = Field(..., description="Search term", min_length=1)
    limit: Optional[int] = Field(10, description="Maximum number of results", ge=1, le=100)


class FieldSearchRequest(SearchRequest):
    """Request model for field search operations."""
    field_type: FieldType = Field(..., description="Type of fields to search")
    state_name: Optional[str] = Field(None, description="Name of the state (required for raw fields)")


class SampleValuesRequest(BaseModel):
    """Request model for sample values."""
    field_name: str = Field(..., description="Name of the field")
    state_name: str = Field(..., description="Name of the state")
    limit: int = Field(10, description="Number of sample values", ge=1, le=50)


class ExportRequest(BaseModel):
    """Request model for data export."""
    state_name: str = Field(..., description="Name of the state")
    counties: List[str] = Field(..., description="List of selected counties")
    raw_fields: List[str] = Field(default_factory=list, description="List of selected raw fields")
    additional_fields: List[str] = Field(default_factory=list, description="List of selected additional fields")
    filter_expression: Optional[str] = Field(None, description="Filter expression for data")
    distinct: bool = Field(False, description="Whether to return distinct records only")
    distinct_by: Optional[str] = Field(None, description="Attribute to distinct by (e.g., location_id, block_geoid, county, brand_name)")
    competition_location_level: bool = Field(False, description="Whether to use competition location level logic")


class ExportResponse(BaseModel):
    """Response model for export operations."""
    export_id: str = Field(..., description="Unique export identifier")
    status: str = Field(..., description="Export status")
    message: str = Field(..., description="Export message")
    download_url: Optional[str] = Field(None, description="Download URL for exported file")
    data: Optional[List[Dict[str, Any]]] = Field(None, description="Exported data")


class ErrorResponse(BaseModel):
    """Response model for error messages."""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[Any] = Field(None, description="Additional error details")


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str = Field(..., description="Service status")
    timestamp: float = Field(..., description="Current timestamp")
    version: str = Field(..., description="Application version")
    database_status: Optional[str] = Field(None, description="Database connection status")
