import pytest
from fastapi.testclient import TestClient

from backend.db import connect, metadata
from backend.main import app


@pytest.fixture
def database(tmp_path, monkeypatch):
    """A database file of the test's own, so the tests never touch real data."""
    monkeypatch.setenv("ACCOUNTABLE_DB", str(tmp_path / "test.db"))


@pytest.fixture
def client(database):
    """The API with an empty database: its tables exist, so no sample data is added."""
    engine = connect()
    metadata.create_all(engine)
    engine.dispose()
    with TestClient(app) as client:
        yield client


@pytest.fixture
def seeded_client(database):
    """The API as it first starts, filling a new database with the sample data."""
    with TestClient(app) as client:
        yield client
