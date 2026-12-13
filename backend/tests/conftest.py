"""Shared pytest fixtures.

Every test gets a fresh SQLite database file in a temp directory, so tests
are isolated from each other and from the developer's local database.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    db_url = f"sqlite:///{tmp_path / 'test.db'}"
    app = create_app(database_url=db_url)
    with TestClient(app) as c:
        yield c
