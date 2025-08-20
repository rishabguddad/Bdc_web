"""
Configuration management for BDC Web Application.
Handles environment variables and encrypted database credentials.
"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import validator
from cryptography.fernet import Fernet
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """
    Application settings with encrypted database credential handling.
    
    This class manages all configuration including:
    - Database connection (with encrypted credentials)
    - API settings
    - Security settings
    - Logging configuration
    """
    
    # Database Configuration
    DB_NAME: str
    DB_USER: str  # Encrypted
    DB_PASSWORD: str  # Encrypted
    DB_HOST: str
    DB_PORT: int = 5432
    
    # Fernet Key for decrypting credentials
    FERNET_KEY: str
    
    # Application Configuration
    FLASK_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    
    # API Configuration
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "BDC Web Application"
    
    # Security
    SECRET_KEY: str = "your_secret_key_here_change_this_in_production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS Configuration
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8080"]
    
    # Logging Configuration
    LOG_TO_FILE: bool = True
    LOG_FILE_PATH: str = "./logs/app.log"
    
    # Decrypted database credentials (computed properties)
    _decrypted_user: Optional[str] = None
    _decrypted_password: Optional[str] = None
    
    @validator('BACKEND_CORS_ORIGINS', pre=True)
    def assemble_cors_origins(cls, v):
        """Parse CORS origins from string or list."""
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._decrypt_credentials()
    
    def _decrypt_credentials(self):
        """
        Decrypt database credentials using Fernet key.
        
        This method decrypts the encrypted username and password
        stored in environment variables using the provided Fernet key.
        """
        try:
            # Initialize Fernet cipher
            fernet = Fernet(self.FERNET_KEY.encode())
            
            # Decrypt username
            if self.DB_USER:
                encrypted_user = self.DB_USER.encode()
                self._decrypted_user = fernet.decrypt(encrypted_user).decode()
                logger.info("Successfully decrypted database username")
            
            # Decrypt password
            if self.DB_PASSWORD:
                encrypted_password = self.DB_PASSWORD.encode()
                self._decrypted_password = fernet.decrypt(encrypted_password).decode()
                logger.info("Successfully decrypted database password")
                
        except Exception as e:
            logger.error(f"Failed to decrypt database credentials: {str(e)}")
            raise ValueError(f"Database credential decryption failed: {str(e)}")
    
    @property
    def decrypted_user(self) -> str:
        """Get decrypted database username."""
        if not self._decrypted_user:
            raise ValueError("Database username not decrypted")
        return self._decrypted_user
    
    @property
    def decrypted_password(self) -> str:
        """Get decrypted database password."""
        if not self._decrypted_password:
            raise ValueError("Database password not decrypted")
        return self._decrypted_password
    
    @property
    def database_url(self) -> str:
        """
        Get complete database connection URL.
        
        Returns:
            str: PostgreSQL connection URL with decrypted credentials
        """
        # Use psycopg (psycopg3) driver explicitly to avoid falling back to psycopg2
        return (
            f"postgresql+psycopg://{self.decrypted_user}:{self.decrypted_password}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        case_sensitive = True


# Create global settings instance
settings = Settings()

# Log configuration status (without sensitive data)
logger.info(f"Configuration loaded for environment: {settings.FLASK_ENV}")
logger.info(f"Database host: {settings.DB_HOST}")
logger.info(f"Database name: {settings.DB_NAME}")
logger.info(f"API version: {settings.API_V1_STR}")
