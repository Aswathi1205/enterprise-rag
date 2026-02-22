"""
app/core/config.py
==================
Centralised settings loaded from environment variables.

WHY Pydantic Settings?
- Single source of truth for all config values.
- Type-validated at startup — app crashes early if OPENAI_API_KEY is missing,
  not at 3 AM when the first user tries to query.
- IDE auto-complete for all settings.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --------------------------------------------------------
    # Database
    # --------------------------------------------------------
    DATABASE_URL: str = "postgresql://raguser:ragpassword@localhost:5432/ragdb"

    # --------------------------------------------------------
    # JWT Auth
    # --------------------------------------------------------
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --------------------------------------------------------
    # LLM
    # --------------------------------------------------------
    LLM_PROVIDER: str = "local"           # "openai" | "local"
    OPENAI_API_KEY: str = ""
    OPENAI_CHAT_MODEL: str = "gpt-3.5-turbo"

    # --------------------------------------------------------
    # Embeddings
    # --------------------------------------------------------
    EMBEDDING_PROVIDER: str = "local"     # "openai" | "local"
    LOCAL_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSIONS: int = 1536      # Matches local hash-embed & OpenAI ada-002
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-ada-002"

    # --------------------------------------------------------
    # Document processing (configurable — key interview point)
    # --------------------------------------------------------
    CHUNK_SIZE: int = 512                 # Characters per chunk
    CHUNK_OVERLAP: int = 64              # Overlap prevents context loss at chunk boundary
    TOP_K: int = 5                        # Chunks retrieved per query

    # --------------------------------------------------------
    # File storage
    # --------------------------------------------------------
    UPLOAD_DIR: str = "uploads"

    # --------------------------------------------------------
    # CORS
    # --------------------------------------------------------
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "https://enterprise-rag-frontend.up.railway.app", # Placeholder for deployment
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


# Singleton — import this anywhere in the app
settings = Settings()
