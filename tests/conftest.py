"""Shared pytest fixtures.

Each test runs against a fresh in-memory SQLite database. The application's
``get_db`` dependency is overridden so no test ever touches a real file, and a
``StaticPool`` keeps the single in-memory connection alive across the threaded
test client.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import create_app


@pytest.fixture(autouse=True)
def media_root(tmp_path):
    """Point the media store at an isolated temp directory for every test."""

    settings = get_settings()
    original = settings.media_root
    settings.media_root = str(tmp_path / "media")
    yield settings.media_root
    settings.media_root = original


@pytest.fixture()
def engine():
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    # Import models so every table is registered before create_all.
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=eng)
    try:
        yield eng
    finally:
        Base.metadata.drop_all(bind=eng)
        eng.dispose()


@pytest.fixture()
def session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def db_session(session_factory) -> Iterator[Session]:
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(session_factory) -> Iterator[TestClient]:
    app = create_app()

    def _override_get_db() -> Iterator[Session]:
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    # Build the client WITHOUT the context manager so app lifespan (which would
    # initialise the on-disk engine) does not run.
    yield TestClient(app)
    app.dependency_overrides.clear()
