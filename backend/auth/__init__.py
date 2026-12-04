"""CareBridge authentication: passwords, JWT tokens, repository and service."""

from .passwords import PasswordError, hash_password, validate_password, verify_password
from .repository import EmailAlreadyRegistered, UserRepository
from .service import (
    AuthenticationError,
    AuthService,
    ConflictError,
    ValidationError,
)
from .tokens import TokenError, create_access_token, decode_access_token

__all__ = [
    "AuthenticationError",
    "AuthService",
    "ConflictError",
    "EmailAlreadyRegistered",
    "PasswordError",
    "TokenError",
    "UserRepository",
    "ValidationError",
    "create_access_token",
    "decode_access_token",
    "hash_password",
    "validate_password",
    "verify_password",
]
