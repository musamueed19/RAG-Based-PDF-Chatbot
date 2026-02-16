"""Unit tests for configuration."""

import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsConfigDict

from app.config import Settings, get_settings


def test_settings_loads_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that settings load from environment variables."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-123")
    monkeypatch.setenv("DEBUG", "true")

    settings = Settings()
    assert settings.openai_api_key == "test-key-123"
    assert settings.debug is True


def test_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that default values are correct when only required env is set."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-defaults")
    # Ensure port is not set so we get config default (8111)
    monkeypatch.delenv("PORT", raising=False)
    settings = Settings()
    assert settings.app_name == "PDF Bot"
    assert settings.app_version == "0.1.0"
    assert settings.host == "0.0.0.0"
    assert settings.port == 8111


def test_settings_missing_required_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that missing required key raises ValidationError."""
    # Remove the key from environment and don't load from .env
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    # Clear cached settings
    import app.config as config_module

    config_module._settings = None

    # Temporarily disable .env file loading
    original_config = Settings.model_config
    Settings.model_config = SettingsConfigDict(env_file=None)

    try:
        with pytest.raises(ValidationError):
            Settings()
    finally:
        # Restore original config
        Settings.model_config = original_config


def test_get_settings_singleton(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that get_settings returns the same instance (singleton pattern)."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-singleton-key")
    import app.config as config_module
    config_module._settings = None
    settings1 = get_settings()
    settings2 = get_settings()
    assert settings1 is settings2
    assert id(settings1) == id(settings2)
