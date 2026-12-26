"""Environment-driven application configuration using Pydantic Settings."""

from __future__ import annotations

import secrets
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Ephemeral per-process CSPRNG fallback used ONLY in non-production when SECRET_KEY is unset.
_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(48)


class Settings(BaseSettings):
    """Typed runtime settings loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application metadata
    app_name: str = Field(
        default="Enterprise Intelligence & Autonomous AI Platform",
        description="Display name of the API application.",
    )
    app_version: str = Field(default="0.1.0", description="Semantic version.")
    environment: Literal["development", "staging", "production", "test"] = Field(
        default="development",
        description="Deployment environment identifier.",
    )
    debug: bool = Field(default=False, description="Enable debug behavior.")
    api_v1_prefix: str = Field(default="/api/v1", description="Version 1 API base prefix.")

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Root log level.",
    )
    log_json: bool = Field(
        default=False,
        description="Emit logs as structured JSON when true.",
    )

    # Security & Token settings (must be provided via environment in production)
    secret_key: str = Field(
        default="",
        description="Secret key for JWT signing (loaded from SECRET_KEY env var).",
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT signing algorithm.")
    jwt_issuer: str = Field(default="eip-api", description="JWT issuer claim.")
    access_token_expire_minutes: int = Field(default=15, ge=1, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    password_reset_expire_minutes: int = Field(default=30, ge=5, le=180)
    invitation_expire_hours: int = Field(default=72, ge=1, le=336)
    refresh_cookie_name: str = Field(default="eip_refresh_token")
    cookie_secure: bool = Field(
        default=False,
        description="Set True behind HTTPS in staging/production.",
    )
    cookie_samesite: Literal["lax", "strict", "none"] = Field(
        default="lax",
        description="Refresh cookie SameSite policy ('none' required for Vercel->Render cross-site cookies).",
    )
    expose_dev_tokens: bool = Field(
        default=False,
        description=(
            "When True in development/test only, returns password reset and invitation "
            "tokens in API responses to facilitate local testing without SMTP."
        ),
    )

    # Demo Company (Nexora Technologies Pvt. Ltd.) settings
    demo_mode_enabled: bool = Field(
        default=True,
        description="Expose fictional demo login accounts for Nexora Technologies Pvt. Ltd.",
    )
    demo_user_password: str = Field(
        default="NexoraDemo@2026!",
        description="Demo-only password for fictional Nexora Technologies accounts (never used in prod).",
    )

    # Rate limiting
    rate_limit_enabled: bool = Field(default=True)
    rate_limit_auth_requests: int = Field(default=20, ge=1, le=1000)
    rate_limit_auth_window_seconds: int = Field(default=60, ge=1, le=3600)

    # CORS
    backend_cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        description="Comma-separated list of allowed CORS origins.",
    )

    # Database
    database_url: str = Field(
        default="postgresql+psycopg2://localhost:5432/eip_db",
        description="SQLAlchemy database connection URL.",
    )
    db_pool_size: int = Field(default=10, ge=1, le=100)
    db_max_overflow: int = Field(default=20, ge=0, le=100)
    db_pool_pre_ping: bool = Field(default=True)
    db_echo: bool = Field(default=False)

    # Redis (optional during local execution)
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL.",
    )
    redis_connect_timeout_seconds: float = Field(default=1.5, gt=0.1, le=30.0)

    # Document Storage & Processing (Phase 3 + Production Backblaze B2 / S3)
    storage_backend: Literal["local", "s3"] = Field(
        default="local",
        description="Object storage backend: 'local' for dev/single-node, 's3' for Backblaze B2 / Amazon S3.",
    )
    upload_storage_dir: str = Field(
        default="./storage/documents",
        description="Local object storage directory for uploaded documents.",
    )
    s3_bucket: str = Field(
        default="",
        description="Private Backblaze B2 or Amazon S3 bucket name when storage_backend='s3'.",
    )
    s3_region: str = Field(
        default="",
        description="Exact region matching S3_ENDPOINT_URL (e.g. from s3.<region>.backblazeb2.com).",
    )
    s3_endpoint_url: str = Field(
        default="",
        description="Backblaze B2 S3-compatible endpoint URL (https://s3.<region>.backblazeb2.com).",
    )
    s3_access_key_id: str = Field(
        default="",
        description="Backblaze B2 Application Key ID / S3 access key ID (from env; never hardcoded).",
    )
    s3_secret_access_key: str = Field(
        default="",
        description="Backblaze B2 Application Key secret / S3 secret key (from env; never hardcoded).",
    )
    s3_prefix: str = Field(
        default="documents",
        description="Object key prefix inside the bucket.",
    )
    qdrant_url: str = Field(
        default="",
        description="Optional Qdrant Cloud endpoint URL (default vector store uses PostgreSQL pgvector).",
    )
    qdrant_api_key: str = Field(
        default="",
        description="Optional Qdrant Cloud API key.",
    )
    max_upload_size_mb: int = Field(default=20, ge=1, le=100)
    default_chunk_size: int = Field(default=600, ge=100, le=4000)
    default_chunk_overlap: int = Field(default=100, ge=0, le=1000)

    # Embeddings, Retrieval & Reranking (Phase 3)
    embedding_model_name: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        description="Sentence Transformers model identifier.",
    )
    embedding_dimension: int = Field(default=384, ge=64, le=4096)
    reranker_model_name: str = Field(
        default="cross-encoder/ms-marco-TinyBERT-L-2-v2",
        description="Cross-encoder model identifier for second-stage reranking.",
    )
    reranker_enabled: bool = Field(default=True)
    rag_top_k: int = Field(default=5, ge=1, le=20)
    rag_candidate_k: int = Field(default=15, ge=5, le=100)
    rag_min_relevance_score: float = Field(
        default=0.18,
        ge=0.0,
        le=1.0,
        description="Minimum semantic score threshold below which uncertainty is reported.",
    )
    hf_local_files_only: bool = Field(
        default=False,
        description="When True, load Hugging Face models strictly from local cache.",
    )

    # LLM Provider Configuration (Phase 3)
    llm_provider: Literal["local_hf", "openai_compatible", "extractive"] = Field(
        default="local_hf",
        description="Active generation backend.",
    )
    llm_model_name: str = Field(
        default="google/flan-t5-base",
        description="Local Hugging Face or remote OpenAI-compatible model name.",
    )
    llm_api_base_url: str = Field(
        default="",
        description="Base URL for OpenAI-compatible endpoints (e.g. vLLM, Ollama, OpenAI).",
    )
    llm_api_key: str = Field(
        default="",
        description="API key for external LLM provider (loaded from env; never hardcoded).",
    )
    llm_temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    llm_max_new_tokens: int = Field(default=256, ge=32, le=2048)
    llm_request_timeout_seconds: float = Field(default=30.0, gt=1.0, le=180.0)

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Normalize Neon/Render postgres:// or postgresql:// URLs to psycopg2 dialect."""
        url = value.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg2://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg2://" + url[len("postgresql://") :]
        return url

    @field_validator("api_v1_prefix")
    @classmethod
    def validate_prefix(cls, value: str) -> str:
        """Normalize API prefix to start with a single slash and have no trailing slash."""
        normalized = value.strip()
        if not normalized.startswith("/"):
            normalized = f"/{normalized}"
        return normalized.rstrip("/") or "/api/v1"

    @model_validator(mode="after")
    def validate_production_security(self) -> Settings:
        """Reject unsafe defaults in production environments."""
        if self.environment == "production":
            if not self.secret_key or self.secret_key.startswith("CHANGE_ME"):
                raise ValueError("SECRET_KEY must be set to a strong value in production.")
            if self.expose_dev_tokens:
                raise ValueError("EXPOSE_DEV_TOKENS must be False in production.")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be True in production.")
            if self.storage_backend == "s3" and not self.s3_bucket:
                raise ValueError("S3_BUCKET must be configured when STORAGE_BACKEND=s3.")
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE must be True when COOKIE_SAMESITE='none'.")
        return self

    @property
    def effective_secret_key(self) -> str:
        """Return configured secret key, or an ephemeral CSPRNG key in dev/test only."""
        if self.secret_key and not self.secret_key.startswith("CHANGE_ME"):
            return self.secret_key
        if self.environment == "production":
            raise ValueError("SECRET_KEY must be configured in production.")
        return _EPHEMERAL_DEV_SECRET

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list without trailing slashes."""
        return [
            origin.strip().rstrip("/")
            for origin in self.backend_cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def is_sqlite(self) -> bool:
        """Return True when the configured database backend is SQLite."""
        return self.database_url.startswith("sqlite")

    @property
    def database_backend(self) -> str:
        """Return the safe database driver scheme without credentials."""
        if "://" not in self.database_url:
            return "unknown"
        return self.database_url.split("://", 1)[0].split("+", 1)[0]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()
