import os

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET"] = "test-only-secret-not-used-anywhere-else"

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.clock import get_now
from app.database import Base, get_db, make_engine
from app.main import app

PASSWORD = "example-test-password"


class Clock:
    def __init__(self):
        self.now = datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def client(tmp_path, clock):
    """A fresh database and a controllable clock for every test."""
    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)

    def override_get_db():
        with TestSession() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_now] = lambda: clock.now
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def login(client):
    """Register a user and return the headers that carry their token."""

    def _login(name):
        data = {"email": f"{name}@example.com", "password": PASSWORD}
        client.post("/auth/register", json=data)
        token = client.post("/auth/login", json=data).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _login