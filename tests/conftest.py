"""Shared test setup, imported by pytest before any test module.

Unit tests must run on a machine with no Postgres and no .env file, so a
database URL is injected before gateway modules are imported (they read
settings at import time). Tests that touch data use an in-memory SQLite
engine swapped in through FastAPI's dependency_overrides.
"""

import os

os.environ.setdefault(
    "INFERDESK_DATABASE_URL",
    "postgresql+psycopg://inferdesk:inferdesk@localhost:5432/inferdesk",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from gateway.db import Base, get_db  # noqa: E402
from gateway.main import app  # noqa: E402


@pytest.fixture()
def test_engine():
    # StaticPool + check_same_thread=False: a single shared in-memory
    # database, visible from every thread TestClient spins up.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    import gateway.models  # noqa: F401  (register tables before create_all)

    Base.metadata.create_all(engine)
    return engine


@pytest.fixture()
def client(test_engine):
    testing_session = sessionmaker(bind=test_engine, expire_on_commit=False)

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    # No `with` block on purpose: entering TestClient runs the lifespan,
    # which would run create_all against the real Postgres engine.
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def db_session(test_engine):
    with sessionmaker(bind=test_engine)() as session:
        yield session
