"""Unit tests for typed application configuration."""

import os
from pathlib import Path
from unittest.mock import patch

from university_rag.core.config import Settings, get_settings


def test_default_settings_initialization() -> None:
    """Verify default configuration values initialize cleanly without .env."""
    with patch.dict(Settings.model_config, {"env_file": None}):
        settings = Settings()

    assert settings.APP_NAME == "University Knowledge Assistant"
    assert settings.APP_VERSION == "0.1.0"
    assert settings.ENVIRONMENT in ["development", "testing", "staging", "production"]
    assert settings.API_V1_STR == "/api/v1"
    assert settings.PORT == 8000
    assert isinstance(settings.DATA_DIR, Path)
    assert settings.LLM_PROVIDER == "gemini"
    assert settings.VECTOR_DB_TYPE == "qdrant"


def test_settings_environment_override() -> None:
    """Verify environment variables take precedence over defaults."""
    env_overrides = {
        "APP_NAME": "Custom University Bot",
        "PORT": "9000",
        "LOG_LEVEL": "WARNING",
        "DEBUG": "false",
        "ENVIRONMENT": "production",
    }
    with patch.dict(os.environ, env_overrides):
        custom_settings = Settings()
        assert custom_settings.APP_NAME == "Custom University Bot"
        assert custom_settings.PORT == 9000
        assert custom_settings.LOG_LEVEL == "WARNING"
        assert custom_settings.DEBUG is False
        assert custom_settings.ENVIRONMENT == "production"


def test_get_settings_caching() -> None:
    """Verify get_settings returns the same cached instance."""
    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2


def test_openrouter_fallback_chain_preserved_when_only_llm_model_set() -> None:
    """Ensure free-tier fallback models stay active even if LLM_MODELS is empty."""
    with patch.dict(Settings.model_config, {"env_file": None}):
        s = Settings(
            LLM_PROVIDER="openrouter",
            LLM_MODEL="particle-ai/particle-1:free",
            LLM_MODELS="",
            LLM_MAX_PRICE=0.0,
        )
    assert s.llm_model_list[0] == "particle-ai/particle-1:free"
    assert len(s.llm_model_list) >= 4
    assert "google/gemma-4-31b-it:free" in s.llm_model_list
