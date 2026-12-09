import json
from functools import lru_cache
from typing import Any

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Core application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # --- Application Metadata ---
    APP_NAME: str = "AI Interview Intelligence & Coaching Platform"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # --- API Routing ---
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_HOST: str = "127.0.0.1"
    BACKEND_PORT: int = 8000
    PORT: int | None = None
    FRONTEND_URL: str = "http://localhost:5173"

    # --- Database Configuration (PostgreSQL 16 / asyncpg) ---
    DATABASE_URL: str = (
        "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/ai_interview_intelligence"
    )
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 1800
    DATABASE_ECHO: bool = False

    # --- CORS Configuration ---
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # --- Logging & Observability (Phase 19) ---
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "text"  # "text" | "json"

    # --- Security & JWT ---
    JWT_SECRET_KEY: str = "dev_insecure_jwt_secret_key_change_in_production_32b"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # --- Cloud Storage (Phase 19) ---
    STORAGE_BACKEND: str = "local"  # "local" | "s3"
    S3_BUCKET_NAME: str | None = None
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None
    S3_PRESIGNED_EXPIRATION_SECONDS: int = 900

    # --- AI Model & Provider Configuration ---
    AI_PROVIDER: str = "auto"  # "auto" | "openai" | "gemini" | "deterministic"
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-1.5-flash"
    AI_REQUEST_TIMEOUT_SECONDS: float = 8.0
    AI_MAX_RETRIES: int = 2
    AI_TEMPERATURE: float = 0.2
    AI_MAX_TOKENS: int = 1500

    # --- RAG & Company Context Configuration ---
    RAG_RELEVANCE_THRESHOLD: float = 0.25
    RAG_TOP_K: int = 4
    RAG_MAX_DOCUMENT_SIZE_BYTES: int = 1_000_000
    RAG_CHUNK_SIZE: int = 700
    RAG_CHUNK_OVERLAP: int = 100
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    GEMINI_EMBEDDING_MODEL: str = "text-embedding-004"

    # --- Coding & Execution Security Configuration (Phase 15 & 19) ---
    CODE_EXECUTION_ENABLED: bool = True
    CODE_MAX_SOURCE_BYTES: int = 64_000
    CODE_EXECUTION_TIMEOUT_SECONDS: float = 4.0
    CODE_MAX_OUTPUT_BYTES: int = 30_000
    CODE_MAX_TEST_CASES: int = 25
    CODE_ALLOWED_LANGUAGES: list[str] = ["python", "javascript"]
    CODE_SUBMISSION_RATE_LIMIT_SECONDS: float = 1.0
    SANDBOX_MODE: str = "development_subprocess"  # "docker" | "development_subprocess"
    SANDBOX_DOCKER_IMAGE: str = "ai-interview-sandbox:latest"

    # --- Voice & Speech Intelligence Configuration (Phase 16) ---
    VOICE_ENABLED: bool = True
    VOICE_MAX_AUDIO_BYTES: int = 15_000_000
    VOICE_SAMPLE_RATE: int = 16_000
    VOICE_DEFAULT_PERSONA: str = "interviewer_neutral"
    VOICE_BARGE_IN_ENABLED: bool = True
    VOICE_STT_PROVIDER: str = "auto"
    VOICE_TTS_PROVIDER: str = "auto"


    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, v: Any) -> str:
        """Normalize standard postgresql:// or postgres:// connection strings to asyncpg driver."""
        if isinstance(v, str):
            v_stripped = v.strip()
            if v_stripped.startswith("postgres://"):
                return v_stripped.replace("postgres://", "postgresql+asyncpg://", 1)
            elif v_stripped.startswith("postgresql://") and not v_stripped.startswith(
                "postgresql+asyncpg://"
            ):
                return v_stripped.replace("postgresql://", "postgresql+asyncpg://", 1)
            elif v_stripped.startswith("sqlite://") and not v_stripped.startswith(
                "sqlite+aiosqlite://"
            ):
                return v_stripped.replace("sqlite://", "sqlite+aiosqlite://", 1)
            return v_stripped
        return str(v)

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Any) -> list[str]:
        """Allow CORS_ORIGINS to be provided as a comma-separated string, JSON list, or list."""
        if isinstance(v, str):
            v_stripped = v.strip()
            if v_stripped.startswith("[") and v_stripped.endswith("]"):
                try:
                    return json.loads(v_stripped)
                except json.JSONDecodeError:
                    pass
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        elif isinstance(v, (list, set, tuple)):
            return [str(origin) for origin in v]
        return ["http://localhost:5173", "http://127.0.0.1:5173"]

    @property
    def sync_database_url(self) -> str:
        """Derive synchronous database URL for Alembic migration commands."""
        url = self.DATABASE_URL
        if url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql://", 1)
        elif url.startswith("sqlite+aiosqlite://"):
            return url.replace("sqlite+aiosqlite://", "sqlite://", 1)
        return url

    STRICT_PRODUCTION_VALIDATION: bool = False

    @property
    def is_production(self) -> bool:
        """Check if application is running in production mode."""
        return self.ENVIRONMENT.lower() == "production"

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """Enforce strict security standards in production environment when strict validation is enabled."""
        if self.PORT is not None:
            self.BACKEND_PORT = self.PORT
        if self.is_production and self.STRICT_PRODUCTION_VALIDATION:
            if self.JWT_SECRET_KEY == "dev_insecure_jwt_secret_key_change_in_production_32b":
                raise ValueError(
                    "Insecure default JWT_SECRET_KEY cannot be used in production environment! "
                    "Set a secure JWT_SECRET_KEY via environment variable."
                )
            if self.STORAGE_BACKEND == "s3" and not self.S3_BUCKET_NAME:
                raise ValueError(
                    "S3_BUCKET_NAME must be specified when STORAGE_BACKEND is 's3'."
                )
        return self


@lru_cache
def get_settings() -> Settings:
    """Cached factory function to retrieve application settings."""
    return Settings()


settings: Settings = get_settings()
