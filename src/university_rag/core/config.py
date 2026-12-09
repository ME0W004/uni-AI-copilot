"""Typed application settings managed via pydantic-settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_OPENROUTER_FREE_MODELS = (
    "particle-ai/particle-1:free,"
    "google/gemma-4-31b-it:free,"
    "google/gemma-4-26b-a4b-it:free,"
    "openrouter/free"
)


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
    ALLOWED_ORIGINS: str = ""
    RATE_LIMIT_PER_MINUTE: int = 30
    ENABLE_DEMO_ROUTES: bool = False

    # Local / Container Storage Paths (Liara persistent disk mounts to DATA_STORAGE_DIR)
    DATA_DIR: Path = Path("knowledge_base")
    RAW_DATA_DIR: Path = Path("knowledge_base/raw")
    CURATED_DATA_DIR: Path = Path("knowledge_base/curated")
    MANIFESTS_DIR: Path = Path("knowledge_base/manifests")
    DATA_STORAGE_DIR: Path = Path("local_storage")
    QDRANT_PATH: Path | None = None
    QDRANT_URL: str | None = None
    SQLITE_PATH: Path | None = None
    MODEL_CACHE_DIR: Path | None = None

    # Relational Database Configuration
    DATABASE_URL: str = "sqlite+aiosqlite:///./local_storage/dev.db"

    # Vector Database Configuration
    VECTOR_DB_TYPE: str = "qdrant"
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_GRPC_PORT: int = 6334
    QDRANT_API_KEY: str | None = Field(default=None, description="Optional vector DB secret key")
    QDRANT_COLLECTION_NAME: str = "university_documents"

    # LLM Provider Configuration
    LLM_PROVIDER: str = "gemini"
    LLM_ENABLED: bool = False
    LLM_FREE_TIER_VERIFIED: bool = False
    LLM_BASE_URL: str = "https://openrouter.ai/api/v1"
    LLM_API_KEY: str | None = Field(
        default=None, description="Optional LLM API key; configured in .env"
    )
    LLM_MODEL: str = "gemini-2.5-flash"
    LLM_MODELS: str = ""
    LLM_MAX_PRICE: float | None = 0.0
    LLM_TIMEOUT_SECONDS: float = 35.0
    LLM_MAX_RETRIES: int = 1
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_OUTPUT_TOKENS: int = 1500

    # Embedding Provider Configuration
    EMBEDDING_PROVIDER: Literal["fastembed", "openai_compatible", "disabled", "gemini"] = (
        "fastembed"
    )
    EMBEDDING_BASE_URL: str = "https://openrouter.ai/api/v1"
    EMBEDDING_API_KEY: str | None = Field(default=None, description="Optional Embedding API key")
    EMBEDDING_MODEL: str = "minishlab/potion-multilingual-128M"
    EMBEDDING_DIMENSION: int = 256

    # Retrieval, Reranking & Abstention Parameters
    RETRIEVAL_MODE: Literal["hybrid", "bm25"] = "hybrid"
    RETRIEVAL_TOP_K: int = 5
    RETRIEVAL_CANDIDATE_K: int = 10
    RERANKING_ENABLED: bool = True
    RERANKER_MODEL: str = "BAAI/bge-reranker-v2-m3-int8"
    MIN_RELEVANCE_SCORE: float = 0.08
    DEFAULT_LANGUAGE: str = "fa"

    @property
    def resolved_storage_dir(self) -> Path:
        return self.DATA_STORAGE_DIR

    @property
    def resolved_qdrant_path(self) -> Path:
        return (
            self.QDRANT_PATH if self.QDRANT_PATH is not None else self.DATA_STORAGE_DIR / "qdrant"
        )

    @property
    def resolved_sqlite_path(self) -> Path:
        return (
            self.SQLITE_PATH if self.SQLITE_PATH is not None else self.DATA_STORAGE_DIR / "app.db"
        )

    @property
    def resolved_model_cache_dir(self) -> Path:
        return (
            self.MODEL_CACHE_DIR
            if self.MODEL_CACHE_DIR is not None
            else self.DATA_STORAGE_DIR / "models"
        )

    @property
    def resolved_index_dir(self) -> Path:
        return self.DATA_STORAGE_DIR / "index"

    @property
    def llm_model_list(self) -> list[str]:
        """Ordered model fallback chain parsed from LLM_MODELS or openrouter defaults."""
        if self.LLM_MODELS.strip():
            models = [m.strip() for m in self.LLM_MODELS.split(",") if m.strip()]
            if models:
                return models
        defaults = [m.strip() for m in DEFAULT_OPENROUTER_FREE_MODELS.split(",") if m.strip()]
        if self.LLM_PROVIDER == "openrouter" and self.LLM_MAX_PRICE == 0.0:
            merged: list[str] = []
            primary = self.LLM_MODEL.strip()
            if primary.endswith(":free"):
                merged.append(primary)
            for item in defaults:
                if item not in merged:
                    merged.append(item)
            return merged
        if self.LLM_MODEL.strip():
            return [self.LLM_MODEL.strip()]
        return defaults

    @property
    def allowed_origin_list(self) -> list[str]:
        """CORS origins; allows wildcard only in DEBUG mode when ALLOWED_ORIGINS is empty."""
        if self.ALLOWED_ORIGINS.strip():
            return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]
        return ["*"] if self.DEBUG else []


@lru_cache
def get_settings() -> Settings:
    """Return cached instance of application settings."""
    return Settings()
