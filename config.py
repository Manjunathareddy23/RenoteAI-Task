import os
from datetime import datetime, timedelta
from typing import Optional, Set
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./renote_ai.db"
    
    # JWT
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # File upload
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB
    ALLOWED_EXTENSIONS: str = "pdf,txt"  # Changed to string
    
    # Groq API
    GROQ_API_KEY: str = ""
    
    # RAG Configuration
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    TOP_K_DOCS: int = 3
    
    class Config:
        env_file = ".env"


settings = Settings()

# Convert ALLOWED_EXTENSIONS string to set
allowed_extensions_set = set(ext.strip() for ext in settings.ALLOWED_EXTENSIONS.split(','))

# Create uploads directory if it doesn't exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
