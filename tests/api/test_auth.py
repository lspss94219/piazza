from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select

from app.database import get_db
from app.main import app
from app.models import User
from app.security import create_token
from tests.conftest import PASSWORD

OLGA = {"email": "olga@example.com", "password": PASSWORD}

BUSINESS_ENDPOINTS = [
    ("post", "/posts"),
    ("get", "/posts"),
    ("get", "/posts/1"),
    ("put", "/posts/1/reaction"),
    ("post", "/posts/1/comments"),
    ("get", "/topics/Tech/most-active"),
]


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_returns_only_public_details(client):
    response = client.post("/auth/register", json=OLGA)
    assert response.status_code == 201
    assert response.json() == {"id": 1, "email": "olga@example.com"}


def test_password_is_stored_as_a_hash(client):
    client.post("/auth/register", json=OLGA)
    with contextmanager(app.dependency_overrides[get_db])() as db:
        stored = db.scalar(select(User)).password_hash
    assert stored != PASSWORD
    assert stored.startswith("$argon2")


@pytest.mark.parametrize("email", ["olga@example.com", "OLGA@example.com"])
def test_duplicate_registration_is_rejected(client, email):
    client.post("/auth/register", json=OLGA)
    response = client.post("/auth/register", json={**OLGA, "email": email})
    assert response.status_code == 409


@pytest.mark.parametrize(
    "change",
    [{"password": "wrong-password"}, {"email": "nobody@example.com"}],
    ids=["wrong_password", "unknown_email"],
)
def test_incorrect_login_is_rejected(client, change):
    client.post("/auth/register", json=OLGA)
    response = client.post("/auth/login", json={**OLGA, **change})
    assert response.status_code == 401
    assert "access_token" not in response.json()


@pytest.mark.parametrize(
    "data",
    [
        {"email": "not-an-email", "password": PASSWORD},
        {"email": "olga@example.com", "password": "short"},
        {"email": "olga@example.com"},
    ],
    ids=["bad_email", "short_password", "missing_password"],
)
def test_invalid_registration_is_rejected(client, data):
    response = client.post("/auth/register", json=data)
    assert response.status_code == 422


def test_validation_error_does_not_repeat_the_password(client):
    data = {"email": "olga@example.com", "password": "secret"}
    response = client.post("/auth/register", json=data)
    assert response.status_code == 422
    assert "secret" not in response.text


@pytest.mark.parametrize("method, path", BUSINESS_ENDPOINTS)
def test_business_endpoints_require_a_token(client, method, path):
    response = client.request(method, path)
    assert response.status_code == 401


def test_malformed_token_is_rejected(client):
    response = client.get("/posts", headers=bearer("not-a-token"))
    assert response.status_code == 401


def test_token_signed_with_another_secret_is_rejected(client):
    client.post("/auth/register", json=OLGA)
    expires = datetime.now(timezone.utc) + timedelta(minutes=5)
    forged = jwt.encode(
        {"sub": "1", "exp": expires}, "a-different-secret-" * 3, algorithm="HS256"
    )
    response = client.get("/posts", headers=bearer(forged))
    assert response.status_code == 401


def test_expired_token_is_rejected(client):
    client.post("/auth/register", json=OLGA)
    expired = create_token(1, lifetime=timedelta(seconds=-1))
    response = client.get("/posts", headers=bearer(expired))
    assert response.status_code == 401