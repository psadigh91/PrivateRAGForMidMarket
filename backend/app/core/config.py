"""Application configuration using Pydantic Settings."""
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field, PostgresDsn, validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "AWS Private RAG"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")

    # API
    API_V1_PREFIX: str = "/api/v1"
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
    ]

    # Database
    DATABASE_URL: PostgresDsn = Field(
        default="postgresql://postgres:postgres@localhost:5432/privaterag",
        env="DATABASE_URL"
    )
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10

    # Redis (for caching and Celery)
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        env="REDIS_URL"
    )

    # Qdrant Vector Database
    QDRANT_HOST: str = Field(default="localhost", env="QDRANT_HOST")
    QDRANT_PORT: int = Field(default=6333, env="QDRANT_PORT")
    QDRANT_GRPC_PORT: int = Field(default=6334, env="QDRANT_GRPC_PORT")
    QDRANT_API_KEY: Optional[str] = Field(default=None, env="QDRANT_API_KEY")
    QDRANT_COLLECTION_NAME: str = "document_chunks"

    # Ollama (LLM Inference)
    OLLAMA_BASE_URL: str = Field(
        default="http://localhost:11434",
        env="OLLAMA_BASE_URL"
    )
    OLLAMA_MODEL: str = Field(default="llama3.1:8b", env="OLLAMA_MODEL")
    OLLAMA_TEMPERATURE: float = 0.7
    OLLAMA_MAX_TOKENS: int = 2048

    # Embedding Model
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    EMBEDDING_BATCH_SIZE: int = 32

    # Document Processing
    CHUNK_SIZE: int = 500  # tokens
    CHUNK_OVERLAP: int = 50  # tokens
    MAX_FILE_SIZE_MB: int = 100
    ALLOWED_MIME_TYPES: list[str] = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/plain",
        "text/markdown",
        "text/csv",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ]

    # Search
    SEARCH_TOP_K: int = 5
    SEARCH_SCORE_THRESHOLD: float = 0.7
    USE_RERANKING: bool = False

    # AWS
    AWS_REGION: str = Field(default="us-west-2", env="AWS_REGION")
    AWS_ACCESS_KEY_ID: Optional[str] = Field(default=None, env="AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY: Optional[str] = Field(default=None, env="AWS_SECRET_ACCESS_KEY")

    # S3
    S3_BUCKET_NAME: str = Field(default="privaterag-documents", env="S3_BUCKET_NAME")
    S3_PRESIGNED_URL_EXPIRATION: int = 3600  # seconds

    # Security
    SECRET_KEY: str = Field(
        default="your-secret-key-change-in-production",
        env="SECRET_KEY"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = ["*"]
    CORS_ALLOW_HEADERS: list[str] = ["*"]

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60

    # Logging
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    LOG_FORMAT: str = "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"

    # Sentry (Error Tracking)
    SENTRY_DSN: Optional[str] = Field(default=None, env="SENTRY_DSN")

    # Celery
    CELERY_BROKER_URL: str = Field(
        default="redis://localhost:6379/1",
        env="CELERY_BROKER_URL"
    )
    CELERY_RESULT_BACKEND: str = Field(
        default="redis://localhost:6379/2",
        env="CELERY_RESULT_BACKEND"
    )

    # Workspace Quotas
    DEFAULT_STORAGE_QUOTA_GB: int = 10
    DEFAULT_QUERY_QUOTA_PER_DAY: int = 1000

    # Conversation Settings
    MAX_CONVERSATION_HISTORY: int = 5
    MAX_CONTEXT_TOKENS: int = 4000

    class Config:
        """Pydantic config."""
        env_file = ".env"
        case_sensitive = True

    def __init__(self, **kwargs):
        """Initialize settings with validation."""
        super().__init__(**kwargs)
        self._validate_production_settings()

    def _validate_production_settings(self):
        """Validate critical settings for production environment."""
        if self.ENVIRONMENT == "production":
            # Check for weak SECRET_KEY
            weak_keys = [
                "your-secret-key-change-in-production",
                "dev-secret-key",
                "changeme",
                "secret",
            ]
            if any(weak in self.SECRET_KEY.lower() for weak in weak_keys):
                raise ValueError(
                    "CRITICAL: Weak SECRET_KEY detected in production environment! "
                    "Generate a strong key with: openssl rand -hex 32"
                )

            # Check for short SECRET_KEY
            if len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "CRITICAL: SECRET_KEY is too short for production! "
                    "Must be at least 32 characters. "
                    "Generate with: openssl rand -hex 32"
                )


# Global settings instance
settings = Settings()
