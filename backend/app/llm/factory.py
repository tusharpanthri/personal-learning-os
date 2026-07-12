"""Chat LLM provider factory.

Both providers implement LangChain's `BaseChatModel` interface (`.invoke`,
`.stream`, `.astream`), so callers never branch on provider — swapping
LLM_PROVIDER in .env is enough. Groq is the default (fast, generous free
tier); Ollama is the offline/rate-limit fallback.
"""

from functools import lru_cache

from langchain_core.language_models.chat_models import BaseChatModel

from app.config import Settings, get_settings


@lru_cache
def get_chat_model(settings: Settings | None = None) -> BaseChatModel:
    """Return the configured chat LLM as a LangChain `BaseChatModel` instance.

    Cached via `lru_cache` so the underlying provider client (Groq or
    Ollama) is constructed once per process. Callers should invoke this with
    no arguments in normal use; `settings` exists mainly as a seam for tests
    to pass an explicit `Settings` instance.

    `temperature=0.2` is used for both providers to keep answers grounded
    and consistent (low but non-zero, since this is a Q&A/study-aid tool,
    not a creative-writing one).

    Args:
        settings: Optional explicit settings; defaults to `get_settings()`.

    Returns:
        A `ChatGroq` or `ChatOllama` instance depending on `settings.llm_provider`.

    Raises:
        RuntimeError: If `llm_provider` is "groq" but no API key is configured.
        ValueError: If `llm_provider` is not "groq" or "ollama".
    """
    settings = settings or get_settings()

    if settings.llm_provider == "groq":
        from langchain_groq import ChatGroq

        if not settings.groq_api_key:
            raise RuntimeError(
                "LLM_PROVIDER=groq but GROQ_API_KEY is not set. "
                "Get a free key at https://console.groq.com/keys "
                "or set LLM_PROVIDER=ollama to use a local model instead."
            )
        return ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0.2,
            streaming=True,
        )

    if settings.llm_provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            base_url=settings.ollama_base_url,
            model=settings.ollama_llm_model,
            temperature=0.2,
        )

    raise ValueError(f"Unknown LLM_PROVIDER: {settings.llm_provider!r}")
