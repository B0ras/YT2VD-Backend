
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    client_url: str = "http://localhost:5173"
    minio_url: str
    minio_public_url: str | None = None
    minio_region: str = "us-east-1"
    minio_key: str
    minio_event_name: str
    minio_secret: str
    keycloack_url: str
    keycloack_realm: str
    keycloack_client_id: str
    keycloack_client_secret: str
    debug: bool = False

    model_config = SettingsConfigDict(env_file=".env")


@lru_cache
def get_settings():
    return Settings()