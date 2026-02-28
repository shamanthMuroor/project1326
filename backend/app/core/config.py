"""
Application configuration using Pydantic Settings.
Reads from environment variables / .env file.
"""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    debug: bool = False

    # Database — uses aiosqlite driver for async support
    database_url: str = "sqlite+aiosqlite:///./autosense.db"

    # CORS
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:80"]

    # HuggingFace
    hf_cache_dir: str = ".cache"
    # Set to True to skip downloading real models (uses mock inference instead)
    # Useful for CI / demo environments without GPU
    hf_use_mock: bool = True

    # CAN bus simulation
    can_tick_hz: float = 10.0  # Telemetry frame rate
    can_fault_injection_enabled: bool = True

    # Anomaly detection
    anomaly_zscore_threshold: float = 2.5
    anomaly_window_size: int = 50


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
