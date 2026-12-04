from datetime import datetime, timedelta, timezone

import pytest

from auth.tokens import (
    DEFAULT_EXPIRES_SECONDS,
    TokenError,
    create_access_token,
    decode_access_token,
    get_expires_seconds,
    get_jwt_secret,
)

SECRET = "unit-test-secret-0123456789abcdef"


def test_round_trip_preserves_claims():
    token = create_access_token("user-1", "patient", secret=SECRET, expires_seconds=60)

    payload = decode_access_token(token, secret=SECRET)

    assert payload["sub"] == "user-1"
    assert payload["role"] == "patient"
    assert payload["type"] == "access"
    assert payload["exp"] > payload["iat"]


def test_expired_token_is_rejected():
    issued_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    token = create_access_token(
        "user-1",
        "patient",
        secret=SECRET,
        expires_seconds=30,
        now=issued_at,
    )

    with pytest.raises(TokenError, match="expired"):
        decode_access_token(token, secret=SECRET)


def test_wrong_secret_is_rejected():
    token = create_access_token("user-1", "patient", secret=SECRET, expires_seconds=60)

    with pytest.raises(TokenError, match="Invalid token"):
        decode_access_token(token, secret="different-secret-0123456789abcdef")


def test_tampered_token_is_rejected():
    token = create_access_token("user-1", "patient", secret=SECRET, expires_seconds=60)
    tampered = token[:-1] + ("a" if token[-1] != "a" else "b")

    with pytest.raises(TokenError):
        decode_access_token(tampered, secret=SECRET)


def test_missing_token_is_rejected():
    with pytest.raises(TokenError, match="Missing token"):
        decode_access_token("", secret=SECRET)
    with pytest.raises(TokenError, match="Missing token"):
        decode_access_token(None, secret=SECRET)


def test_secret_comes_from_environment(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "environment-secret-0123456789abcdef")
    token = create_access_token("user-1", "caregiver", expires_seconds=60)

    payload = decode_access_token(token)

    assert payload["sub"] == "user-1"
    assert payload["role"] == "caregiver"


def test_missing_secret_environment_raises(monkeypatch):
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        get_jwt_secret()
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        create_access_token("user-1", "patient")


def test_expiry_defaults_and_override(monkeypatch):
    monkeypatch.delenv("JWT_ACCESS_TOKEN_EXPIRES", raising=False)
    assert get_expires_seconds() == DEFAULT_EXPIRES_SECONDS

    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRES", "120")
    token = create_access_token("user-1", "patient", secret=SECRET)
    payload = decode_access_token(token, secret=SECRET)
    assert payload["exp"] - payload["iat"] == 120


def test_invalid_expiry_environment_is_rejected(monkeypatch):
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRES", "soon")
    with pytest.raises(RuntimeError, match="integer"):
        get_expires_seconds()

    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRES", "0")
    with pytest.raises(RuntimeError, match="positive"):
        get_expires_seconds()

