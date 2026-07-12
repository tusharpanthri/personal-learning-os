"""Thin Embeddings adapter around the raw `cohere` SDK.

We talk to Cohere directly instead of via `langchain-cohere`: that partner
package's version support lags Cohere's SDK releases and the pinned
combinations we tried had broken imports (langchain-cohere==0.4.2 needs an
older `cohere` than what's resolvable, and 0.6.0 requires the langchain-core
1.x line). This class implements the same `Embeddings` interface
(`embed_documents` / `embed_query`) that langchain-cohere would have, so it's
a drop-in for the rest of the RAG code either way.
"""

import cohere
from langchain_core.embeddings import Embeddings


class CohereEmbeddings(Embeddings):
    """LangChain-compatible `Embeddings` wrapper around Cohere's `embed` endpoint."""

    def __init__(self, api_key: str, model: str) -> None:
        self._client = cohere.Client(api_key=api_key)
        self._model = model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of document chunks for storage.

        Uses `input_type="search_document"`: Cohere's v3 embedding models are
        trained asymmetrically, with separate document- and query-side
        embeddings, so documents and queries must use different input types
        to land in the same comparable vector space (see `embed_query`).
        """
        response = self._client.embed(texts=texts, model=self._model, input_type="search_document")
        return list(response.embeddings)

    def embed_query(self, text: str) -> list[float]:
        """Embed a single search query, using the query-side input type (see `embed_documents`)."""
        response = self._client.embed(texts=[text], model=self._model, input_type="search_query")
        return list(response.embeddings[0])
