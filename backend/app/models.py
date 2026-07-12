"""SQLAlchemy ORM models mapping directly to the tables created by
`Base.metadata.create_all` in main.py (see db/init.sql for the one-time
`CREATE EXTENSION vector` that pgvector's `Vector` column type depends on).
"""

import uuid
from datetime import datetime, timezone

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import get_settings
from app.db import Base

settings = get_settings()


def _uuid() -> uuid.UUID:
    """Default-value factory for primary keys (`mapped_column(default=...)` needs a callable, not a value)."""
    return uuid.uuid4()


def _now() -> datetime:
    """Default-value factory for `created_at` columns; always UTC regardless of server/client timezone."""
    return datetime.now(timezone.utc)


class Document(Base):
    """A user-ingested source (an uploaded file or a block of pasted notes).

    `status` tracks the async ingestion lifecycle driven by
    `ingestion.run_ingestion`: starts as "processing", then flips to "ready"
    once its chunks are embedded and stored, or "failed" (with
    `error_message` set) if chunking/embedding raised.
    """

    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)  # "upload" | "paste"
    original_filename: Mapped[str | None] = mapped_column(String(512), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="processing")  # processing|ready|failed
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=_now)

    chunks: Mapped[list["Chunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")
    study_aids: Mapped[list["StudyAid"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class Chunk(Base):
    """One embedded slice of a `Document`'s text, as produced by `ingestion.chunk_text`.

    `embedding` is a fixed-width pgvector column sized from
    `settings.embedding_dim` at import time, so it must match whatever
    embedding provider/model is currently configured (see
    embeddings/factory.py). Switching embedding providers with a different
    output dimension requires re-ingesting existing documents.
    """

    __tablename__ = "chunks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.embedding_dim), nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=_now)

    document: Mapped["Document"] = relationship(back_populates="chunks")


class ChatSession(Base):
    """A conversation thread; groups an ordered sequence of `ChatMessage` rows."""

    __tablename__ = "chat_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    title: Mapped[str] = mapped_column(String(255), nullable=False, default="New chat")
    created_at: Mapped[datetime] = mapped_column(default=_now)

    messages: Mapped[list["ChatMessage"]] = relationship(back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    """A single turn in a `ChatSession`.

    `citations` is only populated on assistant messages: it's a snapshot of
    the retrieved chunks (document, snippet, similarity score) that grounded
    the answer, persisted so chat history can still show sources after the
    fact without re-running retrieval.
    """

    __tablename__ = "chat_messages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # "user" | "assistant"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations: Mapped[list[dict] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=_now)

    session: Mapped["ChatSession"] = relationship(back_populates="messages")


class StudyAid(Base):
    """A generated summary or quiz for a `Document`.

    `content` shape depends on `kind`: for "summary" it's
    `{"summary": str, "key_points": list[str]}`; for "quiz" it's
    `{"questions": [...]}` (see rag/study.py for the exact schema each
    prompt asks the LLM to return).
    """

    __tablename__ = "study_aids"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)  # "summary" | "quiz"
    content: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=_now)

    document: Mapped["Document"] = relationship(back_populates="study_aids")
