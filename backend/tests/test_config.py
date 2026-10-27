"""Tests for centralized configuration and secret handling (Test Group B)."""

import os
from unittest.mock import patch

import pytest
from pydantic import SecretStr

from app.config import Settings, get_settings


def test_default_settings() -> None:
    """Verify default non-secret values when no environment variables are provided."""
    settings = Settings(_env_file=None)
    assert settings.gemini_model == "gemini-2.5-flash"
    assert settings.app_env == "development"
    assert settings.log_level == "INFO"
    assert settings.gemini_api_key is None
    # Security defaults
    assert settings.enable_code_execution is False
    assert settings.max_concurrent_jobs == 2
    assert settings.max_repair_budget == 3


def test_environment_variables_loaded() -> None:
    """Verify that settings correctly load values from environment variables."""
    env_vars = {
        "GEMINI_API_KEY": "test-secret-key-12345",
        "GEMINI_MODEL": "gemini-2.0-flash",
        "APP_ENV": "staging",
        "LOG_LEVEL": "DEBUG",
    }
    with patch.dict(os.environ, env_vars, clear=True):
        settings = Settings(_env_file=None)
        assert settings.gemini_model == "gemini-2.0-flash"
        assert settings.app_env == "staging"
        assert settings.log_level == "DEBUG"
        assert settings.require_gemini_api_key() == "test-secret-key-12345"


def test_google_api_key_fallback_alias() -> None:
    """Verify fallback to GOOGLE_API_KEY if GEMINI_API_KEY is not specified."""
    env_vars = {"GOOGLE_API_KEY": "legacy-google-key"}
    with patch.dict(os.environ, env_vars, clear=True):
        settings = Settings(_env_file=None)
        assert settings.require_gemini_api_key() == "legacy-google-key"


def test_missing_credentials_handled_cleanly() -> None:
    """Verify clear error message is raised when requiring missing Gemini API credentials."""
    settings = Settings(gemini_api_key=None, _env_file=None)
    with pytest.raises(ValueError) as exc_info:
        settings.require_gemini_api_key()

    assert "GEMINI_API_KEY is not configured" in str(exc_info.value)


def test_empty_string_credentials_handled_cleanly() -> None:
    """Verify empty string or whitespace key is treated as missing."""
    settings = Settings(gemini_api_key=SecretStr("   "), _env_file=None)
    with pytest.raises(ValueError) as exc_info:
        settings.require_gemini_api_key()

    assert "GEMINI_API_KEY is not configured" in str(exc_info.value)


def test_secrets_are_never_exposed_in_representations() -> None:
    """Verify secret values are masked in string representations and logging outputs."""
    raw_secret = "sensitive-super-secret-key-xyz987"
    settings = Settings(gemini_api_key=SecretStr(raw_secret), _env_file=None)

    # String representations must mask the secret
    assert raw_secret not in str(settings)
    assert raw_secret not in repr(settings)
    assert raw_secret not in str(settings.gemini_api_key)
    assert raw_secret not in repr(settings.gemini_api_key)
    assert "**********" in repr(settings.gemini_api_key)
