"""Configuration management using Pydantic Settings. Load from env, you must."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """From environment variables, application settings are loaded."""

    # OpenAI configuration
    openai_api_key: str

    # Application settings
    app_name: str = "PDF Bot"
    app_version: str = "0.1.0"
    debug: bool = False

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8111

    # PostgreSQL configuration for Knowledge base
    postgres_host: str = "localhost"
    postgres_port: int = 5433
    postgres_user: str = "postgres"
    postgres_password: str = ""
    postgres_db: str = "pdf_bot"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


# One instance only, the settings shall have (singleton)
_settings: Settings | None = None


def get_settings() -> Settings:
    """The same settings instance, return you must."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
