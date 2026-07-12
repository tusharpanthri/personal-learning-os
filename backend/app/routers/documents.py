"""Document endpoints: list/get/delete, plus the two ingestion entry points
(file upload and pasted text). Ingestion itself runs in the background
(see ingestion.run_ingestion) so these endpoints return as soon as the
`Document` row is created, with `status="processing"`.
"""

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.ingestion import extract_text, run_ingestion
from app.models import Chunk, Document
from app.schemas import DocumentOut, PasteDocumentIn

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_EXTENSIONS = (".pdf", ".txt", ".md")


def _document_to_out(document: Document, chunk_count: int) -> DocumentOut:
    """Build the response schema for a document; `chunk_count` is passed in
    separately since it comes from a join/subquery rather than the ORM object.
    """
    return DocumentOut(
        id=document.id,
        title=document.title,
        source_type=document.source_type,
        original_filename=document.original_filename,
        status=document.status,
        error_message=document.error_message,
        chunk_count=chunk_count,
        created_at=document.created_at,
    )


@router.get("", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)) -> list[DocumentOut]:
    """List all documents, newest first, each with its current chunk count."""
    rows = db.execute(
        select(Document, func.count(Chunk.id))
        .outerjoin(Chunk, Chunk.document_id == Document.id)
        .group_by(Document.id)
        .order_by(Document.created_at.desc())
    ).all()
    return [_document_to_out(doc, count) for doc, count in rows]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: uuid.UUID, db: Session = Depends(get_db)) -> DocumentOut:
    """Fetch a single document by id, including its current chunk count.

    Raises:
        HTTPException: 404 if no document with this id exists.
    """
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    chunk_count = db.scalar(select(func.count(Chunk.id)).where(Chunk.document_id == document_id)) or 0
    return _document_to_out(document, chunk_count)


@router.post("/upload", response_model=DocumentOut, status_code=202)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile,
    db: Session = Depends(get_db),
) -> DocumentOut:
    """Accept an uploaded file, create its `Document` row, and queue background ingestion.

    Text is extracted synchronously (cheap, local) before the background
    task is queued, so a corrupt/unreadable file can still fail ingestion
    with a clear error rather than silently embedding an empty string.

    Raises:
        HTTPException: 400 if the file extension isn't in `ALLOWED_EXTENSIONS`
            or the file is empty.
    """
    if not file.filename or not file.filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(status_code=400, detail=f"Only {ALLOWED_EXTENSIONS} files are supported")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    document = Document(
        title=file.filename,
        source_type="upload",
        original_filename=file.filename,
        status="processing",
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    text = extract_text(file.filename, raw)
    background_tasks.add_task(run_ingestion, document.id, text)

    return _document_to_out(document, 0)


@router.post("/paste", response_model=DocumentOut, status_code=202)
def paste_document(
    payload: PasteDocumentIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> DocumentOut:
    """Accept pasted text as a document, create its `Document` row, and queue background ingestion."""
    document = Document(
        title=payload.title,
        source_type="paste",
        status="processing",
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    background_tasks.add_task(run_ingestion, document.id, payload.content)

    return _document_to_out(document, 0)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    """Delete a document and all of its chunks/study aids (cascade, see models.Document).

    Raises:
        HTTPException: 404 if no document with this id exists.
    """
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    db.delete(document)
    db.commit()
