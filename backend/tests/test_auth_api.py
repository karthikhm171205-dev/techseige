from datetime import datetime, timedelta, timezone

import pytest
from flask import Flask

from api.auth import auth_bp
from auth.passwords import verify_password
from auth.service import AuthService
from auth.tokens import create_access_token, decode_access_token

TEST_SECRET = "api-test-secret-0123456789abcdef"
DEFAULT_PASSWORD = "secret123"


class FakeUserRepository:
    """In-memory stand-in for ``UserRepository`` used by the API tests."""

    def __init__(self):
        self.users = {}
        self._next_id = 0

    def email_exists(self, email):
        return any(user["email"] == email for user in self.users.values())

    def create_user(self, *, email, password_hash, full_name, role, now=None):
        self._next_id += 1
        user_id = f"user-{self._next_id}"
        timestamp = now or datetime.now(timezone.utc)
        document = {
            "_id": user_id,
            "email": email,
            "password_hash": password_hash,
            "full_name": full_name,
            "role": role,
            "is_active": True,
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        self.users[user_id] = document
        return document

    def find_by_email(self, email):
        for user in self.users.values():
            if user["email"] == email:
                return user
        return None

    def find_by_id(self, user_id):
        return self.users.get(str(user_id))


@pytest.fixture
def repository():
    return FakeUserRepository()


@pytest.fixture
def app(repository):
    application = Flask(__name__)
    application.config.update(
        TESTING=True,
        JWT_SECRET_KEY=TEST_SECRET,
        JWT_ACCESS_TOKEN_EXPIRES=3600,
    )
    application.config["AUTH_SERVICE"] = AuthService(repository)
    application.register_blueprint(auth_bp, url_prefix="/api/auth")
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def register(client, **overrides):
    payload = {
        "name": "Test Patient",
        "email": "patient@example.com",
        "password": DEFAULT_PASSWORD,
        "role": "patient",
    }
    payload.update(overrides)
    return client.post("/api/auth/register", json=payload)


def login(client, **overrides):
    payload = {"email": "patient@example.com", "password": DEFAULT_PASSWORD}
    payload.update(overrides)
    return client.post("/api/auth/login", json=payload)


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_creates_hashed_user(client, repository):
    response = register(client)

    assert response.status_code == 201
    body = response.get_json()
    assert body["role"] == "patient"
    assert body["user_id"] in repository.users
    stored = repository.users[body["user_id"]]
    assert stored["password_hash"] != DEFAULT_PASSWORD
    assert verify_password(DEFAULT_PASSWORD, stored["password_hash"])


def test_register_normalizes_email(client, repository):
    register(client, email="Patient@Example.COM")

    stored = next(iter(repository.users.values()))
    assert stored["email"] == "patient@example.com"
    assert login(client, email="patient@example.com").status_code == 200


def test_register_rejects_duplicate_email(client):
    register(client)

    response = register(client)

    assert response.status_code == 409
    assert response.get_json()["error"] == "conflict"


@pytest.mark.parametrize(
    "overrides",
    [
        {"name": ""},
        {"email": "not-an-email"},
        {"password": "short"},
        {"role": "admin"},
        {"unexpected": "field"},
    ],
)
def test_register_rejects_invalid_payloads(client, overrides):
    response = register(client, **overrides)

    assert response.status_code == 400
    assert response.get_json()["error"] == "bad_request"


def test_register_requires_json_body(client):
    response = client.post("/api/auth/register", data="not json")

    assert response.status_code == 400


def test_login_returns_signed_token(client):
    user_id = register(client).get_json()["user_id"]

    response = login(client)

    assert response.status_code == 200
    token = response.get_json()["token"]
    payload = decode_access_token(token, secret=TEST_SECRET)
    assert payload["sub"] == user_id
    assert payload["role"] == "patient"


def test_login_rejects_wrong_password(client):
    register(client)

    response = login(client, password="wrong-password")

    assert response.status_code == 401
    assert response.get_json()["error"] == "unauthorized"


def test_login_rejects_unknown_email(client):
    response = login(client, email="nobody@example.com")

    assert response.status_code == 401


def test_login_requires_credentials(client):
    register(client)

    response = login(client, password="")

    assert response.status_code == 400


def test_me_requires_bearer_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.get_json()["error"] == "unauthorized"


def test_me_returns_current_user(client):
    user_id = register(client).get_json()["user_id"]
    token = login(client).get_json()["token"]

    response = client.get("/api/auth/me", headers=auth_header(token))

    assert response.status_code == 200
    user = response.get_json()["user"]
    assert user == {
        "id": user_id,
        "name": "Test Patient",
        "email": "patient@example.com",
        "role": "patient",
    }


def test_me_rejects_malformed_token(client):
    response = client.get("/api/auth/me", headers=auth_header("not-a-token"))

    assert response.status_code == 401


def test_me_rejects_token_signed_with_other_secret(client):
    register(client)
    token = create_access_token(
        "user-1", "patient", secret="other-secret-value-0123456789abcdef", expires_seconds=60
    )

    response = client.get("/api/auth/me", headers=auth_header(token))

    assert response.status_code == 401


def test_me_rejects_expired_token(client):
    register(client)
    issued_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    token = create_access_token(
        "user-1",
        "patient",
        secret=TEST_SECRET,
        expires_seconds=30,
        now=issued_at,
    )

    response = client.get("/api/auth/me", headers=auth_header(token))

    assert response.status_code == 401


def test_me_rejects_token_for_unknown_user(client):
    token = create_access_token(
        "missing-user", "patient", secret=TEST_SECRET, expires_seconds=60
    )

    response = client.get("/api/auth/me", headers=auth_header(token))

    assert response.status_code == 401


def test_inactive_user_cannot_login_or_use_token(client, repository):
    user_id = register(client).get_json()["user_id"]
    token = login(client).get_json()["token"]
    repository.users[user_id]["is_active"] = False

    assert login(client).status_code == 401
    assert client.get("/api/auth/me", headers=auth_header(token)).status_code == 401

