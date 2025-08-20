"""
Database models for BDC Web Application.

This module contains SQLAlchemy models for the database tables.
"""

from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

from app.database import Base


class StatesDetail(Base):
    """
    Model for states detail table.
    
    Maps to bdc_schema_dev.dim_states_detail
    """
    __tablename__ = "dim_states_detail"
    __table_args__ = {"schema": "bdc_schema_dev"}
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # State information
    state_name = Column(String(100), nullable=False, index=True)
    state_code = Column(String(2), nullable=False, index=True)
    state_abbr = Column(String(2), nullable=False, index=True)
    
    # Additional fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class County(Base):
    """
    Model for county table.
    
    Maps to bdc_schema_dev.dim_county
    """
    __tablename__ = "dim_county"
    __table_args__ = {"schema": "bdc_schema_dev"}
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # County information
    county = Column(String(200), nullable=False, index=True)
    official_name_state = Column(String(100), nullable=False, index=True)
    fips_code = Column(String(10), nullable=True, index=True)
    
    # Additional fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class WebAddFields(Base):
    """
    Model for web additional fields table.
    
    Maps to bdc_schema_dev.bdc_web_add_fields
    """
    __tablename__ = "bdc_web_add_fields"
    __table_args__ = {"schema": "bdc_schema_dev"}
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Field information
    add_attributes = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Additional fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RequestLog(Base):
    """
    Model for request logging table.
    
    Maps to bdc_schema_dev.request_log
    """
    __tablename__ = "request_log"
    __table_args__ = {"schema": "bdc_schema_dev"}
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Request information
    correlation_id = Column(String(50), nullable=False, index=True)
    method = Column(String(10), nullable=False)
    path = Column(String(500), nullable=False)
    status_code = Column(Integer, nullable=False)
    
    # Client information
    client_ip = Column(String(45), nullable=False)
    user_agent = Column(Text, nullable=True)
    
    # Timing information
    request_time = Column(DateTime, default=datetime.utcnow)
    duration = Column(Integer, nullable=True)  # Duration in milliseconds
    
    # Additional fields
    created_at = Column(DateTime, default=datetime.utcnow)


class EventLog(Base):
    """
    Model for event logging table.
    
    Maps to bdc_schema_dev.event_log
    """
    __tablename__ = "event_log"
    __table_args__ = {"schema": "bdc_schema_dev"}
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Event information
    event_type = Column(String(50), nullable=False, index=True)
    event_data = Column(Text, nullable=True)
    correlation_id = Column(String(50), nullable=True, index=True)
    
    # User information
    user_ip = Column(String(45), nullable=True)
    
    # Timing information
    event_time = Column(DateTime, default=datetime.utcnow)
    
    # Additional fields
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    """
    Model for audit logging table.
    
    Maps to bdc_schema_dev.audit_log
    """
    __tablename__ = "audit_log"
    __table_args__ = {"schema": "bdc_schema_dev"}
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Audit information
    action = Column(String(50), nullable=False, index=True)
    resource_type = Column(String(50), nullable=False)
    resource_id = Column(String(100), nullable=True)
    
    # User information
    user_ip = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    
    # Changes information
    old_values = Column(Text, nullable=True)
    new_values = Column(Text, nullable=True)
    
    # Timing information
    audit_time = Column(DateTime, default=datetime.utcnow)
    
    # Additional fields
    created_at = Column(DateTime, default=datetime.utcnow)


class ExportJob(Base):
    """
    Model for export job tracking table.
    
    Maps to bdc_schema_dev.export_job
    """
    __tablename__ = "export_job"
    __table_args__ = {"schema": "bdc_schema_dev"}
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Job information
    export_id = Column(String(50), nullable=False, unique=True, index=True)
    status = Column(String(20), nullable=False, index=True)  # pending, processing, completed, failed
    
    # Export parameters
    state_name = Column(String(100), nullable=False)
    counties = Column(Text, nullable=True)  # JSON array of counties
    raw_fields = Column(Text, nullable=True)  # JSON array of raw fields
    additional_fields = Column(Text, nullable=True)  # JSON array of additional fields
    filter_expression = Column(Text, nullable=True)
    distinct = Column(Boolean, default=False)
    
    # File information
    file_path = Column(String(500), nullable=True)
    file_size = Column(Integer, nullable=True)
    
    # User information
    user_ip = Column(String(45), nullable=True)
    
    # Timing information
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Additional fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
