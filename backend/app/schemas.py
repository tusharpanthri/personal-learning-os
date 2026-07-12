"""Pydantic request/response models for the FastAPI routers.

Naming convention: `*In` models are request bodies, `*Out` models are
response bodies. `*Out` models set `from_attributes=True` so they can be
constructed directly from SQLAlchemy ORM instances (e.g. `DocumentOut(**doc)`
isn't needed; FastAPI/Pydantic reads attributes off the model object).
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class DocumentOut(BaseModel):
    """Response shape for a document, returned by the list/get/upload/paste endpoints."""

    id: uuid.UUID
    title: str
    source_type: str
    original_filename: str | None
    status: str
    error_message: str | None
    chunk_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class PasteDocumentIn(BaseModel):
    """Request body for POST /documents/paste."""

    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)


class CitationOut(BaseModel):
    """One retrieved source chunk backing an assistant answer, with its similarity score."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    document_title: str
    chunk_index: int
    snippet: str
    similarity: float


class ChatMessageOut(BaseModel):
    """Response shape for a persisted chat message. `citations` is set only on assistant turns."""

    id: uuid.UUID
    role: str
    content: str
    citations: list[CitationOut] | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionOut(BaseModel):
    """Response shape for a chat session (thread), without its messages."""

    id: uuid.UUID
    title: str
    created_at: datetime

    model_config = {"from_attributes": True}


class QueryIn(BaseModel):
    """Request body for POST /query."""

    session_id: uuid.UUID | None = None
    question: str = Field(min_length=1)
    document_ids: list[uuid.UUID] | None = None  # optional scope to specific docs


class StudyAidRequestIn(BaseModel):
    """Request body for POST /study-aids."""

    document_id: uuid.UUID
    kinds: list[str] = Field(default=["summary", "quiz"])
    quiz_question_count: int = 5


class QuizQuestion(BaseModel):
    """Documents the shape of one entry in a quiz StudyAid's `content["questions"]` list.

    Not currently used as a field type anywhere (StudyAidOut.content is a
    plain `dict`, and rag/study.py builds/parses quiz JSON without importing
    this class) — kept as a reference for the expected shape rather than an
    enforced schema.
    """

    question: str
    choices: list[str]
    correct_index: int
    explanation: str


class StudyAidOut(BaseModel):
    """Response shape for a generated study aid.

    `content` is intentionally untyped `dict` because its shape depends on
    `kind` ("summary" vs "quiz" — see rag/study.py for what each one produces).
    """

    id: uuid.UUID
    document_id: uuid.UUID
    kind: str
    content: dict
    created_at: datetime

    model_config = {"from_attributes": True}
