"""Application configuration, loaded from environment variables / .env.

All runtime-tunable values (provider selection, API keys, chunking/retrieval
knobs) live here as a single source of truth so the rest of the app never
reads `os.environ` directly.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed, validated environment configuration for the FastAPI app.

    Field values are populated from environment variables (or `../.env`
    relative to this file, i.e. the repo root) using pydantic-settings.
    Field names map to env vars case-insensitively, e.g. `cohere_api_key`
    reads `COHERE_API_KEY`.
    """

    model_config = SettingsConfigDict(env_file="../.env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/personal_learning_os"

    embedding_provider: str = "cohere"  # cohere | ollama
    llm_provider: str = "groq"  # groq | ollama

    cohere_api_key: str = ""
    cohere_embed_model: str = "embed-english-v3.0"
    embedding_dim: int = 1024

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    ollama_base_url: str = "http://localhost:11434"
    ollama_embed_model: str = "nomic-embed-text"
    ollama_llm_model: str = "llama3.1"

    backend_cors_origins: str = "http://localhost:3000"

    chunk_size: int = 800
    chunk_overlap: int = 120
    retrieval_top_k: int = 5

    @property
    def cors_origins_list(self) -> list[str]:
        """Split the comma-separated `BACKEND_CORS_ORIGINS` env var into a list.

        Stored as a single string because env vars are plain strings; FastAPI's
        CORSMiddleware wants a list, so this parses it once per access.
        """
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide `Settings` instance, constructing it once.

    `lru_cache` makes this a cheap singleton accessor: the first call reads
    and validates the environment, every subsequent call (across all
    modules) returns the same cached instance.
    """
    return Settings()
