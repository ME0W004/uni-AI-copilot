"""Typed application settings managed via pydantic-settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application Environment
    ENVIRONMENT: Literal["development", "staging", "production", "testing"] = "development"
    APP_NAME: str = "University Knowledge Assistant"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # API Server Configuration
    API_V1_STR: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Local Storage Paths
    DATA_DIR: Path = Path("knowledge_base")
    RAW_DATA_DIR: Path = Path("knowledge_base/raw")
    CURATED_DATA_DIR: Path = Path("knowledge_base/curated")
    MANIFESTS_DIR: Path = Path("knowledge_base/manifests")

    # Relational Database Configuration
    DATABASE_URL: str = "sqlite+aiosqlite:///./local_storage/dev.db"

    # Vector Database Configuration (Future: Qdrant)
    VECTOR_DB_TYPE: str = "qdrant"
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_GRPC_PORT: int = 6334
    QDRANT_API_KEY: str | None = Field(default=None, description="Optional vector DB secret key")
    QDRANT_COLLECTION_NAME: str = "university_documents"

    # Future LLM Provider Configuration
    LLM_PROVIDER: str = "gemini"
    LLM_ENABLED: bool = False
    LLM_FREE_TIER_VERIFIED: bool = False
    LLM_API_KEY: str | None = Field(
        default=None, description="Optional LLM API key; not required in Phase 01"
    )
    LLM_MODEL: str = "gemini-2.5-flash"
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_OUTPUT_TOKENS: int = 2048

    # Future Embedding Provider Configuration
    EMBEDDING_PROVIDER: str = "gemini"
    EMBEDDING_API_KEY: str | None = Field(default=None, description="Optional Embedding API key")
    EMBEDDING_MODEL: str = "text-embedding-004"
    EMBEDDING_DIMENSION: int = 768

    # Retrieval and Search Defaults
    RETRIEVAL_TOP_K: int = 5
    RERANKING_ENABLED: bool = False
    MIN_RELEVANCE_SCORE: float = 0.65
    DEFAULT_LANGUAGE: str = "fa"


@lru_cache
def get_settings() -> Settings:
    """Return cached instance of application settings."""
    return Settings()
