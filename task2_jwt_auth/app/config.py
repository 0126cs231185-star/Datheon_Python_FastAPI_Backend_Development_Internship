"""
config.py
=========
Application settings loaded from environment variables (or ``.env`` file).

Uses **pydantic-settings** which reads ``.env`` via ``python-dotenv``
under the hood.  Every value has a safe development default so the app
starts immediately without any manual configuration.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """JWT and application configuration."""

    SECRET_KEY: str = "dev-secret-key-change-in-production-9f8a7b6c"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",          # ignore unrelated env vars
    )


settings = Settings()
