"""Vector similarity search over stored chunks, used by the chat query
endpoint (routers/query.py) to find the chunks most relevant to a question.
Study-aid generation (routers/study.py) does not use this module — it reads
a document's chunks directly, unfiltered by similarity, since it summarizes
the whole document rather than answering a specific question.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Chunk, Document


@dataclass
class RetrievedChunk:
    """A single chunk returned by `retrieve_chunks`, with its computed similarity to the query."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    document_title: str
    chunk_index: int
    content: str
    similarity: float


def retrieve_chunks(
    db: Session,
    query_embedding: list[float],
    top_k: int,
    document_ids: list[uuid.UUID] | None = None,
) -> list[RetrievedChunk]:
    """Find the `top_k` chunks whose embeddings are closest to `query_embedding`.

    Uses pgvector's cosine-distance operator via SQLAlchemy, ordering
    ascending by distance (0 = identical, 2 = opposite) since a smaller
    distance means a closer match; `similarity` is reported as `1 - distance`
    so callers get a more intuitive "higher is better" score.

    Chunks belonging to documents that aren't yet `status == "ready"` are
    excluded, since a still-processing or failed document's chunks may be
    incomplete or embedded with a different provider/dimension mid-failure.

    Args:
        db: Active SQLAlchemy session.
        query_embedding: The embedded search query, same dimensionality as
            the stored `Chunk.embedding` column.
        top_k: Maximum number of chunks to return.
        document_ids: If given, restricts the search to chunks from only
            these documents (used for the chat UI's "scope to documents" filter).

    Returns:
        Up to `top_k` `RetrievedChunk`s, ordered from most to least similar.
    """
    distance = Chunk.embedding.cosine_distance(query_embedding).label("distance")

    stmt = (
        select(Chunk, Document.title, distance)
        .join(Document, Document.id == Chunk.document_id)
        .where(Document.status == "ready")
    )
    if document_ids:
        stmt = stmt.where(Chunk.document_id.in_(document_ids))
    stmt = stmt.order_by(distance).limit(top_k)

    results = db.execute(stmt).all()
    return [
        RetrievedChunk(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            document_title=title,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            similarity=1.0 - float(dist),
        )
        for chunk, title, dist in results
    ]
