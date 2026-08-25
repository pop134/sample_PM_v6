"""Database engine, session factory and declarative base.

Everything that touches the database goes through the helpers defined here so
the rest of the codebase never constructs its own engine or session.
"""

from __future__ import annotations

from collections.abc import Iterator

import sqlite3

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import Settings, get_settings


class Base(DeclarativeBase):
    """Declarative base shared by every ORM model."""


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Enforce foreign keys on SQLite (off by default) so ON DELETE works."""

    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def _engine_options(database_url: str) -> dict:
    """Return keyword arguments tuned for the given database backend."""

    options: dict = {}
    if database_url.startswith("sqlite"):
        # SQLite disallows sharing a connection across threads by default,
        # which breaks the threaded test client and ASGI server.
        options["connect_args"] = {"check_same_thread": False}
    return options


def build_engine(settings: Settings | None = None):
    """Create a SQLAlchemy engine from the supplied (or global) settings."""

    settings = settings or get_settings()
    return create_engine(
        settings.database_url,
        echo=settings.database_echo,
        future=True,
        **_engine_options(settings.database_url),
    )


# The default engine/session factory used by the running application. Tests
# swap the dependency (see :func:`get_db`) rather than mutating these globals.
engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db() -> None:
    """Create any tables that do not yet exist.

    Importing :mod:`app.models` registers every model on :class:`Base` so the
    metadata is complete before ``create_all`` runs.
    """

    import app.models  # noqa: F401  (registers models on Base.metadata)

    Base.metadata.create_all(bind=engine)


def get_db() -> Iterator[Session]:
    """Yield a database session and guarantee it is closed afterwards.

    Used as a FastAPI dependency; tests override it to inject an isolated
    in-memory session.
    """

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
