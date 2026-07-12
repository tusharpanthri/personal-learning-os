"""Chat endpoints: session history and the streaming RAG query endpoint."""

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.responses import StreamingResponse

from app.config import get_settings
from app.db import SessionLocal, get_db
from app.embeddings.factory import get_embeddings
from app.llm.factory import get_chat_model
from app.models import ChatMessage, ChatSession
from app.rag.chain import build_messages
from app.rag.retrieval import RetrievedChunk, retrieve_chunks
from app.schemas import ChatMessageOut, ChatSessionOut, QueryIn

router = APIRouter(tags=["query"])

# How many prior turns to replay as conversation context. Keeps the prompt
# (and therefore latency/cost against free-tier rate limits) bounded even in
# long-running chat sessions.
MAX_HISTORY_MESSAGES = 10


def _event(payload: dict) -> str:
    """Serialize one streamed event as a single newline-delimited JSON line."""
    return json.dumps(payload) + "\n"


@router.get("/sessions", response_model=list[ChatSessionOut])
def list_sessions(db: Session = Depends(get_db)) -> list[ChatSessionOut]:
    sessions = db.execute(select(ChatSession).order_by(ChatSession.created_at.desc())).scalars().all()
    return list(sessions)


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageOut])
def get_session_messages(session_id: uuid.UUID, db: Session = Depends(get_db)) -> list[ChatMessageOut]:
    session = db.get(ChatSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Chat session not found")
    messages = (
        db.execute(select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at))
        .scalars()
        .all()
    )
    return list(messages)


def _get_or_create_session(db: Session, payload: QueryIn) -> ChatSession:
    """Look up `payload.session_id` if given, otherwise start a new session.

    A new session's title is seeded from the first 80 characters of the
    question, since there's no separate "name this chat" step in the UI.

    Raises:
        HTTPException: 404 if `payload.session_id` is set but doesn't exist.
    """
    if payload.session_id:
        session = db.get(ChatSession, payload.session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Chat session not found")
        return session

    session = ChatSession(title=payload.question[:80])
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def _recent_history(db: Session, session_id: uuid.UUID) -> list[tuple[str, str]]:
    """Fetch up to the last `MAX_HISTORY_MESSAGES` turns of a session as (role, content) pairs.

    Called before the current question is persisted (see `query` below), so
    the returned history never includes the question currently being answered.
    """
    history_rows = (
        db.execute(select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at))
        .scalars()
        .all()
    )
    return [(message.role, message.content) for message in history_rows[-MAX_HISTORY_MESSAGES:]]


def _citations_payload(chunks: list[RetrievedChunk]) -> list[dict]:
    """Shape retrieved chunks into the JSON-serializable citation dicts sent to the frontend.

    `snippet` is truncated to 280 characters since citations are meant as a
    preview/attribution, not a full replacement for viewing the source chunk.
    """
    return [
        {
            "chunk_id": str(chunk.chunk_id),
            "document_id": str(chunk.document_id),
            "document_title": chunk.document_title,
            "chunk_index": chunk.chunk_index,
            "snippet": chunk.content[:280],
            "similarity": round(chunk.similarity, 4),
        }
        for chunk in chunks
    ]


@router.post("/query")
def query(payload: QueryIn, db: Session = Depends(get_db)) -> StreamingResponse:
    """Answer a question grounded in the user's ingested documents, streaming the response.

    Streams newline-delimited JSON events in order: `session` (so the
    frontend learns the session id for follow-up questions), `citations`
    (sent before generation starts, so the UI can show sources immediately),
    one or more `token` events as the LLM streams its answer, then either
    `done` (with the persisted assistant message id) or `error`.

    The assistant's reply is persisted only after the full stream completes
    successfully, using a fresh DB session (`SessionLocal()`) opened inside
    the generator rather than the request-scoped `db` session, since
    `Depends(get_db)`'s session may already be closed by the time a
    streaming response finishes sending (FastAPI tears down dependencies
    once the endpoint function returns, not once the response body is fully
    flushed).

    Raises:
        HTTPException: 404 if `payload.session_id` doesn't exist; 502 if the
            embedding provider call fails (raised before streaming starts,
            so it surfaces as a normal JSON error response rather than a
            mid-stream `error` event).
    """
    settings = get_settings()

    session = _get_or_create_session(db, payload)
    history = _recent_history(db, session.id)

    user_message = ChatMessage(session_id=session.id, role="user", content=payload.question)
    db.add(user_message)
    db.commit()

    try:
        query_embedding = get_embeddings().embed_query(payload.question)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Embedding provider error: {exc}") from exc

    chunks = retrieve_chunks(db, query_embedding, settings.retrieval_top_k, payload.document_ids)
    messages = build_messages(payload.question, chunks, history)
    chat_model = get_chat_model()
    session_id = session.id
    citations = _citations_payload(chunks)

    def generate():
        yield _event({"type": "session", "session_id": str(session_id)})
        yield _event({"type": "citations", "citations": citations})

        full_text = ""
        try:
            for chunk in chat_model.stream(messages):
                token = chunk.content or ""
                if token:
                    full_text += token
                    yield _event({"type": "token", "content": token})
        except Exception as exc:  # noqa: BLE001
            yield _event({"type": "error", "message": f"LLM provider error: {exc}"[:500]})
            return

        save_db = SessionLocal()
        try:
            assistant_message = ChatMessage(
                session_id=session_id,
                role="assistant",
                content=full_text,
                citations=citations,
            )
            save_db.add(assistant_message)
            save_db.commit()
            save_db.refresh(assistant_message)
            yield _event({"type": "done", "message_id": str(assistant_message.id)})
        finally:
            save_db.close()

    return StreamingResponse(generate(), media_type="application/x-ndjson")
