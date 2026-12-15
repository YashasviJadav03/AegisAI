"""Configuration loading utilities for AegisAI."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Runtime settings loaded from environment variables and optional .env file."""

    model_config = SettingsConfigDict(
        env_prefix="AEGIS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = "development"
    mock_mode: bool = True
    api_key: str = "dev-local-key"
    log_level: str = "INFO"

    database_url: str = Field(
        default="sqlite:///./aegisai_local.db",
        validation_alias="DATABASE_URL",
    )
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        validation_alias="REDIS_URL",
    )

    base_model_id: str = "Qwen/Qwen2.5-0.5B-Instruct"
    base_model_revision: str = "main"
    vllm_base_url: str = "http://127.0.0.1:8001/v1"
    teacher_provider: str = "mock"
    teacher_api_key: str = ""

    max_input_chars: int = 12000
    max_concurrency: int = 8
    default_deadline_ms: int = 15000


def load_yaml_config(path: str | Path) -> dict[str, Any]:
    """Load a YAML configuration file into a dictionary."""
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(
            f"Expected mapping in YAML config {config_path}, got {type(data).__name__}"
        )
    return data
