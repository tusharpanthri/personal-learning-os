"""Study-aid endpoints: generate and list summaries/quizzes for a document."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.llm.factory import get_chat_model
from app.models import Chunk, Document, StudyAid
from app.rag.study import generate_quiz, generate_summary
from app.schemas import StudyAidOut, StudyAidRequestIn

router = APIRouter(prefix="/study-aids", tags=["study-aids"])


@router.get("/{document_id}", response_model=list[StudyAidOut])
def list_study_aids(document_id: uuid.UUID, db: Session = Depends(get_db)) -> list[StudyAidOut]:
    """List previously generated study aids for a document, newest first."""
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    aids = (
        db.execute(
            select(StudyAid).where(StudyAid.document_id == document_id).order_by(StudyAid.created_at.desc())
        )
        .scalars()
        .all()
    )
    return list(aids)


@router.post("", response_model=list[StudyAidOut])
def create_study_aids(payload: StudyAidRequestIn, db: Session = Depends(get_db)) -> list[StudyAidOut]:
    """Generate and persist the requested study aid kinds ("summary" and/or "quiz") for a document.

    Unlike chat queries, this doesn't do similarity retrieval — it feeds the
    document's full concatenated text to the LLM (see rag/study.py), since
    the goal is to cover the whole document rather than answer one question.

    Both requested kinds are generated before anything is committed, so a
    partial failure (e.g. summary succeeds, quiz generation errors) doesn't
    leave one aid persisted without the other the caller also asked for.

    Raises:
        HTTPException: 404 if the document doesn't exist; 409 if it's not
            yet `status == "ready"` or has no chunks; 502 if generation
            (the LLM call or JSON parsing) fails for either requested kind.
    """
    document = db.get(Document, payload.document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.status != "ready":
        raise HTTPException(status_code=409, detail=f"Document is not ready yet (status={document.status})")

    chunks = (
        db.execute(select(Chunk).where(Chunk.document_id == document.id).order_by(Chunk.chunk_index))
        .scalars()
        .all()
    )
    if not chunks:
        raise HTTPException(status_code=409, detail="Document has no ingested content")

    full_text = "\n\n".join(chunk.content for chunk in chunks)
    chat_model = get_chat_model()
    created: list[StudyAid] = []

    try:
        if "summary" in payload.kinds:
            summary = generate_summary(chat_model, document.title, full_text)
            created.append(StudyAid(document_id=document.id, kind="summary", content=summary))

        if "quiz" in payload.kinds:
            quiz = generate_quiz(chat_model, document.title, full_text, payload.quiz_question_count)
            created.append(StudyAid(document_id=document.id, kind="quiz", content=quiz))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Study aid generation failed: {exc}") from exc

    for aid in created:
        db.add(aid)
    db.commit()
    for aid in created:
        db.refresh(aid)

    return created
