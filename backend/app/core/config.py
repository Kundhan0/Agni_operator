"""Application configuration, logging setup (with credential redaction), and paths."""

from __future__ import annotations

import logging
import re
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AGNI-OPERATOR"
    app_env: str = "development"
    app_version: str = "1.0.0"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8002
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    data_root: Path = PROJECT_ROOT.parent / "agni-operator-data"

    # Single Configurable OpenAI-Compatible External LLM (supports both legacy & short env names)
    llm_provider_name: str = Field(
        default="openai-compatible",
        validation_alias=AliasChoices("LLM_PROVIDER_NAME", "LLM_PROVIDER"),
    )
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model_name: str = Field(
        default="gpt-4o-mini",
        validation_alias=AliasChoices("LLM_MODEL_NAME", "LLM_MODEL"),
    )
    llm_api_key: str = Field(default="", repr=False)
    llm_timeout_seconds: float = Field(
        default=30.0,
        validation_alias=AliasChoices("LLM_TIMEOUT_SECONDS", "LLM_TIMEOUT"),
    )
    llm_max_retries: int = 3
    llm_temperature: float = 0.1
    llm_max_tokens: int = 1200

    # Phase 5: Central AGNI Gateway Read-Only Internal API
    gateway_base_url: str = ""
    gateway_service_key: str = Field(default="", repr=False)
    gateway_timeout_seconds: float = 5.0

    # Configurable Embedding Model
    embedding_provider: str = "local_tfidf_svd"
    embedding_model_name: str = "local-lsa-384"
    embedding_dim: int = 384
    embedding_base_url: str = ""
    embedding_api_key: str = Field(default="", repr=False)

    # PostgreSQL / SQLite
    database_url: str = f"sqlite:///{PROJECT_ROOT / 'storage' / 'agni_operator.db'}"

    # Qdrant
    qdrant_url: str = ""
    qdrant_api_key: str = Field(default="", repr=False)
    qdrant_local_path: str = str(PROJECT_ROOT / "storage" / "qdrant_db")
    qdrant_collection: str = "agni_operator_knowledge"

    # Security & Rate Limiting
    auth_enabled: bool = False
    api_auth_token: str = Field(default="", repr=False)
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    log_level: str = "INFO"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_data_root(self) -> Path:
        return self.data_root

    @property
    def storage_dir(self) -> Path:
        d = PROJECT_ROOT / "storage"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def logs_dir(self) -> Path:
        d = PROJECT_ROOT / "logs"
        d.mkdir(parents=True, exist_ok=True)
        return d


class SecretRedactingFilter(logging.Filter):
    """Ensure API keys, Bearer tokens, and secret credentials never appear in logs."""

    SECRET_PATTERNS = [
        re.compile(r"(Bearer\s+)[A-Za-z0-9\-_\.]+", re.IGNORECASE),
        re.compile(r"(sk-[A-Za-z0-9\-_]{8,})"),
        re.compile(r"(api[_-]?key[\"']?\s*[:=]\s*[\"']?)[^\"'\s,}]+", re.IGNORECASE),
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        for pat in self.SECRET_PATTERNS:
            msg = pat.sub(r"\1[REDACTED]" if pat.groups else "[REDACTED_SECRET]", msg)
        record.msg = msg
        record.args = ()
        return True


def configure_logging(settings: Settings) -> logging.Logger:
    logger = logging.getLogger("agni_operator")
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    redactor = SecretRedactingFilter()

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(fmt)
    stream_handler.addFilter(redactor)
    logger.addHandler(stream_handler)

    file_handler = logging.FileHandler(settings.logs_dir / "agni_operator.log", encoding="utf-8")
    file_handler.setFormatter(fmt)
    file_handler.addFilter(redactor)
    logger.addHandler(file_handler)

    return logger


@lru_cache
def get_settings() -> Settings:
    return Settings()
