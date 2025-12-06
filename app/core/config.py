from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "document-workflow"
    database_url: str = "sqlite:///./documents.db"

    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_secure: bool = False
    minio_bucket: str = "documents"

    openrouter_api_key: str = ""
    openrouter_model: str = "gpt-4o-mini"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    max_file_size_mb: int = 5
    extraction_max_chars: int = 30000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
