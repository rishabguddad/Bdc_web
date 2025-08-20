"""
Logging middleware for BDC Web Application.

This module provides request logging and monitoring functionality.
"""

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import time
import logging
import uuid
from typing import Callable
import json

# Configure logging
logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for logging HTTP requests and responses.
    
    This middleware logs:
    - Request method, path, and headers
    - Response status code and timing
    - Client IP address
    - Request correlation ID
    """
    
    def __init__(self, app, log_requests: bool = True):
        super().__init__(app)
        self.log_requests = log_requests
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process the request and log relevant information.
        
        Args:
            request: FastAPI request object
            call_next: Next middleware or endpoint handler
            
        Returns:
            Response: HTTP response
        """
        # Generate correlation ID for request tracking
        correlation_id = str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        
        # Get client IP
        client_ip = request.client.host if request.client else "unknown"
        
        # Log request start
        start_time = time.time()
        
        if self.log_requests:
            logger.info(
                f"Request started - ID: {correlation_id}, "
                f"Method: {request.method}, "
                f"Path: {request.url.path}, "
                f"Client IP: {client_ip}, "
                f"User-Agent: {request.headers.get('user-agent', 'unknown')}"
            )
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate request duration
            duration = time.time() - start_time
            
            # Log response
            if self.log_requests:
                logger.info(
                    f"Request completed - ID: {correlation_id}, "
                    f"Status: {response.status_code}, "
                    f"Duration: {duration:.3f}s"
                )
            
            # Add correlation ID to response headers
            response.headers["X-Correlation-ID"] = correlation_id
            response.headers["X-Request-Duration"] = f"{duration:.3f}"
            
            return response
            
        except Exception as e:
            # Log error
            duration = time.time() - start_time
            logger.error(
                f"Request failed - ID: {correlation_id}, "
                f"Error: {str(e)}, "
                f"Duration: {duration:.3f}s"
            )
            raise
