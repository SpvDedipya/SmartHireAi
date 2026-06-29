"""
HireLens AI – Database engine, session factory, and init helper.

SQLite is used for local development; swap DATABASE_URL to a
PostgreSQL connection string for production without any code changes.
"""

from __future__ import annotations

import logging
from typing import Generator

from sqlalchemy import Engine, create_engine
from sqlmodel import Session, SQLModel

from app.core.config import settings

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────
# Engine
# ──────────────────────────────────────────────────────────────────
_connect_args: dict = {}
if settings.DATABASE_URL.startswith("sqlite"):
    # SQLite requires this flag to be used with multithreaded servers
    _connect_args = {"check_same_thread": False}

engine: Engine = create_engine(
    settings.DATABASE_URL,
    connect_args=_connect_args,
    echo=settings.APP_DEBUG,   # SQL query logging in dev
)


# ──────────────────────────────────────────────────────────────────
# Session factory (dependency-injectable)
# ──────────────────────────────────────────────────────────────────
def get_session() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a database session per request
    and guarantees it is closed afterwards.

    Usage in a route::

        @router.get("/example")
        def example(db: Session = Depends(get_session)):
            ...
    """
    with Session(engine) as session:
        yield session


# ──────────────────────────────────────────────────────────────────
# Schema initialisation
# ──────────────────────────────────────────────────────────────────
def init_db() -> None:
    """
    Creates all tables defined in SQLModel metadata.
    Called once at application startup via the lifespan hook.
    Safe to call multiple times (CREATE TABLE IF NOT EXISTS).
    """
    # Import models here so SQLModel metadata is populated before create_all
    from app.models import job, candidate, match  # noqa: F401

    SQLModel.metadata.create_all(engine)
    logger.info("Database ready | url=%s", settings.DATABASE_URL)
