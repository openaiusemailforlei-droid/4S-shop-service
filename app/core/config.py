from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "4S Shop Enterprise AI Service"
    app_env: str = "local"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+asyncpg://app:app@localhost:5432/four_s_shop"
    log_level: str = "INFO"
    request_id_header: str = "X-Request-ID"
    registry_admin_token: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
