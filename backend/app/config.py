"""
Central application configuration.
All settings are loaded from environment variables / .env file.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──────────────────────────────────────────────────
    app_env: str = "development"
    demo_mode: bool = False

    # ── Database ─────────────────────────────────────────────
    database_url: str = "sqlite+aiosqlite:///./research_assistant.db"
    sqlite_url: str = "sqlite+aiosqlite:///./research_assistant.db"

    # ── Redis ────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── Auth ─────────────────────────────────────────────────
    jwt_secret_key: str = "dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    jwt_refresh_token_expire_days: int = 7

    # ── LLM ──────────────────────────────────────────────────
    llm_provider: str = "gemini"
    gemini_api_key: Optional[str] = None
    gemini_model: str = "gemini-3.8-flash"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # ── Search ───────────────────────────────────────────────
    search_provider: str = "brave"
    brave_api_key: Optional[str] = None
    tavily_api_key: Optional[str] = None
    serper_api_key: Optional[str] = None

    # ── Academic APIs ─────────────────────────────────────────
    semantic_scholar_api_key: Optional[str] = None
    openalex_email: Optional[str] = None

    # ── News ─────────────────────────────────────────────────
    news_api_key: Optional[str] = None

    # ── Vector store ─────────────────────────────────────────
    vector_store: str = "chromadb"
    chroma_persist_dir: str = "./chroma_db"
    embedding_provider: str = "gemini"

    # ── CORS ─────────────────────────────────────────────────
    cors_origins: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001", "http://127.0.0.1:3001"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return [o.strip() for o in v.split(",")]
        return v

    # ── Rate limiting ─────────────────────────────────────────
    rate_limit_requests_per_minute: int = 60

    # ── Logging ──────────────────────────────────────────────
    log_level: str = "INFO"
    log_file: str = "logs/research_assistant.log"

    # ── Reports ───────────────────────────────────────────────
    reports_dir: str = "./reports"

    # ── Computed helpers ──────────────────────────────────────
    @property
    def is_demo(self) -> bool:
        return self.demo_mode

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    def get_active_db_url(self) -> str:
        """Return PostgreSQL URL if it starts with postgresql, else fall back to SQLite."""
        if self.database_url.startswith("postgresql"):
            return self.database_url
        return self.sqlite_url

    def ensure_dirs(self) -> None:
        """Create required directories if they don't exist."""
        Path(self.reports_dir).mkdir(parents=True, exist_ok=True)
        Path(self.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
        log_dir = Path(self.log_file).parent
        log_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
