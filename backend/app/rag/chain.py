"""Builds the LangChain message list sent to the chat LLM for a RAG query.

The prompt numbers each retrieved chunk and instructs the model to cite
those numbers in its answer; routers/query.py sends the same numbered
citation list to the frontend, so the model's [1], [2]... references line up
with what the UI displays.
"""

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.rag.retrieval import RetrievedChunk

SYSTEM_PROMPT = """You are a study assistant. Answer the user's question using ONLY the \
numbered context excerpts below, which come from the user's own uploaded material.

Rules:
- Cite every claim with the excerpt number it came from, like [1] or [1][3].
- If the context does not contain the answer, say so plainly instead of guessing.
- Be concise and pedagogical: this is a learning tool, not a search engine.

Context:
{context}
"""


def format_context(chunks: list[RetrievedChunk]) -> str:
    """Render retrieved chunks as a numbered context block for the system prompt.

    Numbering is 1-based and follows `chunks`' existing order (already
    ranked by similarity in `retrieve_chunks`), matching the citation
    numbers the model is instructed to use.
    """
    return "\n\n".join(
        f"[{index + 1}] (from \"{chunk.document_title}\")\n{chunk.content}" for index, chunk in enumerate(chunks)
    )


def build_messages(question: str, chunks: list[RetrievedChunk], history: list[tuple[str, str]]) -> list[BaseMessage]:
    """Assemble the full message list for one turn of the chat RAG chain.

    Args:
        question: The user's current question, sent as the final `HumanMessage`.
        chunks: Retrieved context chunks, embedded into the system prompt via `format_context`.
        history: Prior turns in the conversation as `(role, content)` pairs,
            where `role` is `"user"` or `"assistant"` (matching `ChatMessage.role`
            values), oldest first. Replayed as alternating `HumanMessage`/`AIMessage`s
            so the model has conversational context beyond the current question.

    Returns:
        `[SystemMessage, *history_messages, HumanMessage(question)]`, ready to
        pass to a LangChain chat model's `.stream()`/`.invoke()`.
    """
    messages: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT.format(context=format_context(chunks)))]
    for role, content in history:
        messages.append(HumanMessage(content=content) if role == "user" else AIMessage(content=content))
    messages.append(HumanMessage(content=question))
    return messages
