from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )
    app_name: str = "4S Shop Enterprise AI Service"
    app_env: str = "local"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+asyncpg://app:app@localhost:5432/four_s_shop"
    log_level: str = "INFO"
    request_id_header: str = "X-Request-ID"
    registry_admin_token: str = ""
    allow_dev_identity_headers: bool = False
    llm_provider: str = "openai_compatible"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseek-chat"
    embedding_api_key: str = ""
    embedding_base_url: str = "https://api.openai.com/v1"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    reranker_api_key: str = ""
    reranker_base_url: str = "https://api.cohere.com/v2"
    reranker_model: str = "rerank-v3.5"
    max_tool_calls: int = 6
    conversation_context_max_tokens: int = 12000
    conversation_summary_reserve_tokens: int = 2000
    confirmation_secret: str = "replace-this-secret-before-deployment"


@lru_cache
def get_settings() -> Settings:
    return Settings()
