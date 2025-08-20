"""
Security middleware for BDC Web Application.

This module provides security functionality including IP validation.
"""

from fastapi import Request, Response, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
import logging
from typing import Callable, List
import ipaddress

# Configure logging
logger = logging.getLogger(__name__)


class SecurityMiddleware(BaseHTTPMiddleware):
    """
    Middleware for security checks and IP validation.
    
    This middleware provides:
    - IP address validation
    - Security headers
    - Request validation
    """
    
    def __init__(self, app, allowed_networks: List[str] = None):
        super().__init__(app)
        self.allowed_networks = allowed_networks or [
            "127.0.0.0/8",      # Localhost
            "10.0.0.0/8",       # Private network
            "172.16.0.0/12",    # Private network
            "192.168.0.0/16",   # Private network
        ]
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process the request and perform security checks.
        
        Args:
            request: FastAPI request object
            call_next: Next middleware or endpoint handler
            
        Returns:
            Response: HTTP response
            
        Raises:
            HTTPException: If security check fails
        """
        # Get client IP
        client_ip = self._get_client_ip(request)
        
        # Validate IP address
        if not self._is_ip_allowed(client_ip):
            logger.warning(f"Access denied for IP: {client_ip}")
            raise HTTPException(
                status_code=403,
                detail="Access denied: IP not in allowed network"
            )
        
        # Process request
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """
        Get the real client IP address.
        
        Args:
            request: FastAPI request object
            
        Returns:
            str: Client IP address
        """
        # Check for forwarded headers (when behind proxy)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fallback to direct client IP
        if request.client:
            return request.client.host
        
        return "unknown"
    
    def _is_ip_allowed(self, ip_address: str) -> bool:
        """
        Check if IP address is in allowed networks.
        
        Args:
            ip_address: IP address to check
            
        Returns:
            bool: True if IP is allowed, False otherwise
        """
        try:
            ip = ipaddress.ip_address(ip_address)
            
            for network in self.allowed_networks:
                if ip in ipaddress.ip_network(network):
                    return True
            
            return False
            
        except ValueError:
            logger.warning(f"Invalid IP address: {ip_address}")
            return False
