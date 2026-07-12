"""SQLAlchemy engine, session factory, and declarative base for the app.

`SessionLocal` and `get_db` are also imported directly by code that needs a
DB session outside of a FastAPI request (e.g. background tasks in
ingestion.py, and the streaming response body in routers/query.py), since
those run after the request-scoped `Depends(get_db)` session may already be
torn down.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

settings = get_settings()

# pool_pre_ping guards against stale connections after the DB container
# restarts or an idle connection is dropped by a proxy/firewall.
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Shared declarative base; all ORM models in models.py inherit from this."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a request-scoped SQLAlchemy session.

    Usage: `db: Session = Depends(get_db)`. The session is always closed
    after the request completes, even if the endpoint raises.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
