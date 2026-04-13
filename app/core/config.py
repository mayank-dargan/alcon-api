from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # DynamoDB
    DYNAMODB_ENDPOINT_URL: str = "http://localhost:8001"
    DYNAMODB_REGION: str = "us-east-1"
    DYNAMODB_TABLE_NAME: str = "submissions"
    DYNAMODB_COUNTER_TABLE_NAME: str = "counters"
    AWS_ACCESS_KEY_ID: str = "local"
    AWS_SECRET_ACCESS_KEY: str = "local"

    # CORS
    CORS_ALLOWED_ORIGINS: list[str] = ["http://localhost:4200"]

    # Logging
    LOG_LEVEL: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton — parsed and validated once."""
    return Settings()


settings = get_settings()
