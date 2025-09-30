"""
Application settings and configuration.
Single source of truth for environment variables.
"""
import os
from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API Configuration
    app_name: str = "PartSelect Chat Agent"
    debug: bool = False

    # DeepSeek LLM
    deepseek_api_key: str = Field(default="sk-cf13c516627b49809f1ee3ae6710c74f", description="DeepSeek API key")

    # Qdrant Vector Database
    qdrant_url: str = Field(default="http://localhost:6333", description="Qdrant server URL")

    # Embeddings
    embed_model: str = Field(default="all-MiniLM-L6-v2", description="Sentence transformer model")

    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173", "http://localhost:8080"],
        description="Allowed CORS origins"
    )

    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()