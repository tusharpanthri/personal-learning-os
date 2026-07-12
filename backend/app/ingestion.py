"""Document ingestion pipeline: extract text -> chunk -> embed -> persist.

Ingestion is kicked off from routers/documents.py as a FastAPI
`BackgroundTask` (see `run_ingestion`), so it runs after the HTTP response
that created the `Document` row has already been sent. Progress is
communicated back to the client purely through `Document.status`
("processing" -> "ready" | "failed"), which the frontend polls.
"""

import io
import logging
import uuid

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.config import get_settings
from app.db import SessionLocal
from app.embeddings.factory import get_embeddings
from app.models import Chunk, Document

logger = logging.getLogger(__name__)


def extract_text(filename: str, raw: bytes) -> str:
    """Extract plain text from an uploaded file's raw bytes.

    PDFs are parsed page-by-page and joined with blank lines; any other
    extension is treated as UTF-8 text (decoding errors are ignored rather
    than raised, since ingestion should degrade gracefully on odd encodings
    rather than fail outright).

    Args:
        filename: Original filename, used only to sniff the `.pdf` extension.
        raw: The file's raw bytes.

    Returns:
        The extracted text. May be an empty string if a PDF has no
        extractable text (e.g. it's a scanned image).
    """
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    return raw.decode("utf-8", errors="ignore")


def chunk_text(text: str) -> list[str]:
    """Split text into overlapping chunks sized per `settings.chunk_size`/`chunk_overlap`.

    Uses LangChain's `RecursiveCharacterTextSplitter`, which tries to break
    on paragraph/sentence boundaries before falling back to hard character
    splits, so chunks stay reasonably coherent for embedding and retrieval.

    Returns:
        The non-empty, whitespace-trimmed chunks. Can be an empty list if
        `text` is blank or whitespace-only.
    """
    settings = get_settings()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    chunks = [chunk.strip() for chunk in splitter.split_text(text)]
    return [chunk for chunk in chunks if chunk]


def run_ingestion(document_id: uuid.UUID, text: str) -> None:
    """Chunk, embed, and persist a document's content; updates its status as it goes.

    Intended to run as a FastAPI `BackgroundTask`, so it opens its own DB
    session (`SessionLocal()`) rather than reusing the request-scoped one
    from `Depends(get_db)`, which may already be closed by the time this runs.

    On success, `document.status` is set to "ready" and one `Chunk` row is
    inserted per chunk. On any failure (no extractable text, or an
    embedding-provider/DB error), `document.status` is set to "failed" with
    `error_message` populated so the frontend can surface it. This function
    always returns `None`, whether it succeeds or fails; the outcome is
    only observable via the `Document` row.

    Args:
        document_id: The `Document` row to update. If it no longer exists
            (e.g. deleted before the background task ran), this is a no-op.
        text: The already-extracted plain text to chunk and embed.
    """
    db = SessionLocal()
    try:
        document = db.get(Document, document_id)
        if document is None:
            return

        pieces = chunk_text(text)
        if not pieces:
            document.status = "failed"
            document.error_message = "No extractable text found in document."
            db.commit()
            return

        embeddings = get_embeddings().embed_documents(pieces)

        for index, (content, vector) in enumerate(zip(pieces, embeddings)):
            db.add(Chunk(document_id=document.id, chunk_index=index, content=content, embedding=vector))

        document.status = "ready"
        db.commit()
    except Exception as exc:  # noqa: BLE001 - surface any provider/DB error to the UI
        logger.exception("Ingestion failed for document %s", document_id)
        db.rollback()
        # rollback() expires all objects tracked by this session, so re-fetch
        # `document` before mutating it again rather than reusing the stale reference.
        document = db.get(Document, document_id)
        if document is not None:
            document.status = "failed"
            document.error_message = str(exc)[:1000]
            db.commit()
    finally:
        db.close()
