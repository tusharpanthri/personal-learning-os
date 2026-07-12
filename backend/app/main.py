"""FastAPI application entry point: creates the app, wires middleware and
routers, and ensures tables exist on startup. Run via
`uvicorn app.main:app` (see backend/Dockerfile).
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db import Base, engine
from app.routers import documents, query, study

# Import models so their tables register on Base.metadata before create_all.
from app import models  # noqa: F401

settings = get_settings()

app = FastAPI(title="Personal Learning OS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    # Next.js dev bumps to the next free port (3001, 3002, ...) whenever 3000 is
    # taken by another local project, so match any localhost port for local dev
    # in addition to the explicit origins above.
    allow_origin_regex=r"http://localhost:\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router)
app.include_router(query.router)
app.include_router(study.router)


@app.on_event("startup")
def on_startup() -> None:
    """Create any missing tables on process startup.

    This is `create_all` (additive only), not a migration tool: it will
    create tables that don't exist yet but won't alter existing tables to
    match model changes (e.g. a changed column type or a new NOT NULL
    column on an existing table needs a manual migration).
    """
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check used by docker-compose / manual curl checks."""
    return {"status": "ok"}
