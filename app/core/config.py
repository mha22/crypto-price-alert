from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Crypto Price Alert"
    APP_ENV: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = True
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    COINGECKO_BASE_URL: str = "https://api.coingecko.com/api/v3"
    NOBITEX_BASE_URL: str = "https://apiv2.nobitex.ir"
    HTTP_TIMEOUT_SECONDS: float = 5.0
    COINGECKO_API_KEY: str | None = None
    PRICE_CACHE_TTL_SECONDS: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
