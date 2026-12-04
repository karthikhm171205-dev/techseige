"""JWT access-token creation and verification for CareBridge.

The signing secret and lifetime are read from the environment so that they are
never committed. ``decode_access_token`` verifies the signature, the expiry and
the required claims and raises ``TokenError`` for any failure.
"""

import os
from datetime import datetime, timedelta, timezone

import jwt

DEFAULT_ALGORITHM = "HS256"
DEFAULT_EXPIRES_SECONDS = 3600
REQUIRED_CLAIMS = ("sub", "role", "type", "iat", "exp")


class TokenError(Exception):
    """Raised when a token is missing, malformed, expired or badly signed."""


def get_jwt_secret() -> str:
    """Return the configured JWT signing secret."""
    secret = os.getenv("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("JWT_SECRET_KEY environment variable is not set")
    return secret


def get_expires_seconds() -> int:
    """Return the configured access-token lifetime in seconds."""
    raw_value = os.getenv("JWT_ACCESS_TOKEN_EXPIRES")
    if not raw_value:
        return DEFAULT_EXPIRES_SECONDS
    try:
        expires = int(raw_value)
    except ValueError as exc:
        raise RuntimeError("JWT_ACCESS_TOKEN_EXPIRES must be an integer") from exc
    if expires <= 0:
        raise RuntimeError("JWT_ACCESS_TOKEN_EXPIRES must be positive")
    return expires


def create_access_token(
    user_id,
    role,
    *,
    secret=None,
    expires_seconds=None,
    now=None,
) -> str:
    """Create a signed access token for ``user_id`` with the given ``role``."""
    secret = get_jwt_secret() if secret is None else secret
    expires_seconds = (
        get_expires_seconds() if expires_seconds is None else expires_seconds
    )
    if not isinstance(expires_seconds, int) or expires_seconds <= 0:
        raise ValueError("expires_seconds must be a positive integer")

    issued_at = now or datetime.now(timezone.utc)
    if issued_at.tzinfo is None:
        issued_at = issued_at.replace(tzinfo=timezone.utc)
    expires_at = issued_at + timedelta(seconds=expires_seconds)

    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "iat": int(issued_at.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    return jwt.encode(payload, secret, algorithm=DEFAULT_ALGORITHM)


def decode_access_token(token, *, secret=None) -> dict:
    """Verify and decode ``token``, returning its claims."""
    if not token or not isinstance(token, str):
        raise TokenError("Missing token")
    secret = get_jwt_secret() if secret is None else secret
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[DEFAULT_ALGORITHM],
            options={"require": list(REQUIRED_CLAIMS)},
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("Token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise TokenError("Invalid token") from exc

    if payload.get("type") != "access":
        raise TokenError("Invalid token type")
    return payload
