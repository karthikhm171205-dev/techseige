"""Password hashing helpers built on Werkzeug's maintained implementation.

Passwords are never stored in plain text. ``generate_password_hash`` uses a
salted, slow key-derivation function and ``check_password_hash`` performs a
constant-time comparison.
"""

from werkzeug.security import check_password_hash, generate_password_hash

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 1024


class PasswordError(ValueError):
    """Raised when a password does not meet the minimum requirements."""


def validate_password(password: str) -> None:
    """Raise ``PasswordError`` when a password is missing or too weak."""
    if not isinstance(password, str):
        raise PasswordError("password must be a string")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise PasswordError(
            f"password must be at least {MIN_PASSWORD_LENGTH} characters"
        )
    if len(password) > MAX_PASSWORD_LENGTH:
        raise PasswordError("password is too long")


def hash_password(password: str) -> str:
    """Return a salted password hash suitable for storage."""
    validate_password(password)
    return generate_password_hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Return ``True`` only when ``password`` matches ``password_hash``."""
    if not isinstance(password, str) or not isinstance(password_hash, str):
        return False
    try:
        return check_password_hash(password_hash, password)
    except (ValueError, TypeError):
        return False
