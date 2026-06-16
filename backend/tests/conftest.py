"""Shared pytest fixtures.

Tests run against an isolated in-memory SQLite database (StaticPool so every
connection sees the same in-memory DB) and never touch Redis or PostgreSQL.
"""

from __future__ import annotations

import os

# Point the app at SQLite *before* importing app modules so the module-level engine
# never tries to import the Postgres driver.
os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.models  # noqa: F401,E402  (register models on Base.metadata)
from app.api.runs import get_enqueue  # noqa: E402
from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def engine():
    eng = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(eng)
    try:
        yield eng
    finally:
        Base.metadata.drop_all(eng)
        eng.dispose()


@pytest.fixture
def session_factory(engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def db_session(session_factory):
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def enqueued() -> list:
    """Captures run ids passed to the (overridden) training enqueue."""
    return []


@pytest.fixture
def client(session_factory, enqueued):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    def override_enqueue():
        return lambda run_id: enqueued.append(run_id)

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_enqueue] = override_enqueue
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
