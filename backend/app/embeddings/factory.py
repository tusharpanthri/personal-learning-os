"""Embedding provider factory.

Both providers implement LangChain's `Embeddings` interface
(`embed_documents(texts) -> list[list[float]]`, `embed_query(text) -> list[float]`),
so callers never branch on provider — swapping EMBEDDING_PROVIDER in .env is enough.

Cohere and Ollama embedding models output different vector dimensions
(1024 vs 768). EMBEDDING_DIM must match whichever provider is active and the
`chunks.embedding` column, so switching providers requires re-ingesting
documents (see README "Swapping providers").
"""

from functools import lru_cache

from langchain_core.embeddings import Embeddings

from app.config import Settings, get_settings


@lru_cache
def get_embeddings(settings: Settings | None = None) -> Embeddings:
    """Return the configured embedding provider as a LangChain `Embeddings` instance.

    Cached via `lru_cache` so the underlying provider client (Cohere or
    Ollama) is constructed once per process. Callers should invoke this with
    no arguments in normal use; `settings` exists mainly as a seam for tests
    to pass an explicit `Settings` instance. Note `lru_cache` keys strictly
    on the `settings` argument value (`None` by default), not its contents,
    so calling with different `Settings` instances would each get their own
    cached entry rather than sharing one.

    Args:
        settings: Optional explicit settings; defaults to `get_settings()`.

    Returns:
        A `CohereEmbeddings` or `OllamaEmbeddings` instance depending on
        `settings.embedding_provider`.

    Raises:
        RuntimeError: If `embedding_provider` is "cohere" but no API key is configured.
        ValueError: If `embedding_provider` is not "cohere" or "ollama".
    """
    settings = settings or get_settings()

    if settings.embedding_provider == "cohere":
        from app.embeddings.cohere_embeddings import CohereEmbeddings

        if not settings.cohere_api_key:
            raise RuntimeError(
                "EMBEDDING_PROVIDER=cohere but COHERE_API_KEY is not set. "
                "Get a free trial key at https://dashboard.cohere.com/api-keys "
                "or set EMBEDDING_PROVIDER=ollama to use a local model instead."
            )
        return CohereEmbeddings(
            api_key=settings.cohere_api_key,
            model=settings.cohere_embed_model,
        )

    if settings.embedding_provider == "ollama":
        from langchain_ollama import OllamaEmbeddings

        return OllamaEmbeddings(
            base_url=settings.ollama_base_url,
            model=settings.ollama_embed_model,
        )

    raise ValueError(f"Unknown EMBEDDING_PROVIDER: {settings.embedding_provider!r}")
