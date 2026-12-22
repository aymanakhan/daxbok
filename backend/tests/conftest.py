"""Fixtures that every test file can use. pytest finds this file by its name."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from daxbok.api import app
from daxbok.database import create_tables, get_session, make_engine


@pytest.fixture
def engine(tmp_path):
    """A new, empty database file for each test."""
    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    create_tables(engine)
    yield engine
    engine.dispose()  # close the file


@pytest.fixture
def client(engine):
    """A test client whose requests use the test database instead of daxbok.db."""

    def get_test_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session
    yield TestClient(app)
    app.dependency_overrides.clear()
