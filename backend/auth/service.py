"""Authentication service: registration, login and user lookup."""

import re

from .passwords import (
    PasswordError,
    hash_password,
    validate_password,
    verify_password,
)
from .repository import EmailAlreadyRegistered, UserRepository

ROLE_VALUES = ("patient", "caregiver", "doctor")
ALLOWED_REGISTRATION_FIELDS = {"name", "full_name", "email", "password", "role"}
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
NAME_MAX_LENGTH = 120

_DUMMY_HASH = hash_password("carebridge-dummy-password")


class ValidationError(ValueError):
    """Raised when request data fails validation."""


class ConflictError(Exception):
    """Raised when a unique constraint would be violated."""


class AuthenticationError(Exception):
    """Raised when credentials or a token subject are invalid."""


class AuthService:
    """Coordinate password hashing and user persistence for auth endpoints."""

    def __init__(self, repository=None):
        self.repository = repository or UserRepository()

    def register(self, data, *, now=None):
        """Validate ``data`` and create a new active user."""
        validated = self._validate_registration(data)
        if self.repository.email_exists(validated["email"]):
            raise ConflictError("An account with this email already exists")
        try:
            return self.repository.create_user(
                email=validated["email"],
                password_hash=hash_password(validated["password"]),
                full_name=validated["name"],
                role=validated["role"],
                now=now,
            )
        except EmailAlreadyRegistered as exc:
            raise ConflictError("An account with this email already exists") from exc

    def login(self, data):
        """Return the user matching ``data`` or raise ``AuthenticationError``."""
        if not isinstance(data, dict):
            raise ValidationError("JSON body required")

        email = data.get("email")
        password = data.get("password")
        if not isinstance(email, str) or not email.strip():
            raise ValidationError("email is required")
        if not isinstance(password, str) or not password:
            raise ValidationError("password is required")

        email = email.strip().lower()
        user = self.repository.find_by_email(email)
        if user is None:
            verify_password(password, _DUMMY_HASH)
            raise AuthenticationError("Invalid email or password")
        if not user.get("is_active", True):
            raise AuthenticationError("Invalid email or password")
        if not verify_password(password, user.get("password_hash", "")):
            raise AuthenticationError("Invalid email or password")
        return user

    def get_user(self, user_id):
        """Return the active user identified by ``user_id``."""
        user = self.repository.find_by_id(user_id)
        if user is None or not user.get("is_active", True):
            raise AuthenticationError("Invalid or expired token")
        return user

    @staticmethod
    def _validate_registration(data):
        if not isinstance(data, dict):
            raise ValidationError("JSON body required")

        unknown = set(data) - ALLOWED_REGISTRATION_FIELDS
        if unknown:
            raise ValidationError(f"Invalid fields: {', '.join(sorted(unknown))}")

        name = data.get("name") or data.get("full_name")
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("name is required")
        name = name.strip()
        if len(name) > NAME_MAX_LENGTH:
            raise ValidationError(
                f"name must be at most {NAME_MAX_LENGTH} characters"
            )

        email = data.get("email")
        if not isinstance(email, str) or not email.strip():
            raise ValidationError("email is required")
        email = email.strip().lower()
        if not EMAIL_PATTERN.match(email):
            raise ValidationError("email must be a valid email address")

        password = data.get("password")
        if not isinstance(password, str) or not password:
            raise ValidationError("password is required")
        try:
            validate_password(password)
        except PasswordError as exc:
            raise ValidationError(str(exc)) from exc

        role = data.get("role")
        if role not in ROLE_VALUES:
            raise ValidationError("role must be 'patient', 'caregiver', or 'doctor'")

        return {"name": name, "email": email, "password": password, "role": role}
