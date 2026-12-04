"""Authentication Blueprint for CareBridge."""

import re

from flask import Blueprint, current_app, jsonify, request

from api.common import (
    bad_request,
    body,
    conflict,
    missing_fields,
    unauthorized,
    unknown_fields,
)
from auth.service import (
    AuthenticationError,
    ConflictError,
    ValidationError,
)
from auth.tokens import TokenError, create_access_token, decode_access_token
from repo import get_db, oid_str, serialize_user, utcnow
from security import (
    auth_required,
    current_user,
    hash_password,
    issue_token,
    verify_password,
)

auth_bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
ROLES = ("patient", "caregiver", "doctor")
REGISTER_FIELDS = {"name", "full_name", "email", "password", "role"}
LOGIN_FIELDS = {"email", "password"}


def _auth_service():
    """Return an explicit ``AUTH_SERVICE`` when configured by tests."""
    return current_app.config.get("AUTH_SERVICE")


def _bearer_token():
    header = request.headers.get("Authorization", "")
    prefix = "Bearer "
    if not header.startswith(prefix):
        return None
    token = header[len(prefix):].strip()
    return token or None


def _serialize_service_user(user) -> dict:
    return {
        "id": str(user["_id"]),
        "name": user.get("full_name", ""),
        "email": user.get("email", ""),
        "role": user.get("role", ""),
    }


@auth_bp.route("/register", methods=["POST"], strict_slashes=False)
def register():
    """Register a new patient, caregiver, or doctor account."""
    data = body()
    if data is None:
        return bad_request("JSON body required")

    service = _auth_service()
    if service is not None:
        try:
            user = service.register(data)
        except ValidationError as exc:
            return bad_request(str(exc))
        except ConflictError as exc:
            return conflict(str(exc))
        return jsonify(
            {
                "message": "User registered successfully",
                "user_id": str(user["_id"]),
                "role": user["role"],
            }
        ), 201

    extra = unknown_fields(data, REGISTER_FIELDS)
    if extra:
        return extra
    full_name = data.get("name") or data.get("full_name")
    if not full_name or not str(full_name).strip():
        return bad_request("Missing required fields: name")
    error = missing_fields(data, ("email", "password", "role"))
    if error:
        return error

    email = str(data["email"]).strip().lower()
    if not EMAIL_RE.match(email):
        return bad_request("email must be a valid e-mail address")
    if data["role"] not in ROLES:
        return bad_request("role must be 'patient', 'caregiver', or 'doctor'")
    if len(str(data["password"])) < 8:
        return bad_request("password must be at least 8 characters")

    db = get_db()
    if db.users.find_one({"email": email}):
        return conflict("An account with this e-mail already exists")

    now = utcnow()
    doc = {
        "email": email,
        "password_hash": hash_password(str(data["password"])),
        "full_name": str(full_name).strip(),
        "role": data["role"],
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }
    result = db.users.insert_one(doc)
    return jsonify(
        {
            "message": "User registered successfully",
            "user_id": oid_str(result.inserted_id),
            "role": doc["role"],
        }
    ), 201


@auth_bp.route("/login", methods=["POST"], strict_slashes=False)
def login():
    """Verify credentials and issue a JWT access token."""
    data = body()
    if data is None:
        return bad_request("JSON body required")

    service = _auth_service()
    if service is not None:
        try:
            user = service.login(data)
        except ValidationError as exc:
            return bad_request(str(exc))
        except AuthenticationError as exc:
            return unauthorized(str(exc))
        token = create_access_token(
            user["_id"],
            user["role"],
            secret=current_app.config.get("JWT_SECRET_KEY"),
            expires_seconds=int(current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES", 3600)),
        )
        return jsonify(
            {
                "message": "Login successful",
                "token": token,
                "user_id": str(user["_id"]),
                "role": user["role"],
            }
        ), 200

    extra = unknown_fields(data, LOGIN_FIELDS)
    if extra:
        return extra
    error = missing_fields(data, ("email", "password"))
    if error:
        return error

    email = str(data["email"]).strip().lower()
    user = get_db().users.find_one({"email": email})
    if not user or not verify_password(user["password_hash"], str(data["password"])):
        return unauthorized("Invalid e-mail or password")
    if not user.get("is_active", True):
        return unauthorized("Account is inactive")

    return jsonify(
        {
            "message": "Login successful",
            "token": issue_token(user),
            "user_id": oid_str(user["_id"]),
            "role": user["role"],
        }
    ), 200


@auth_bp.route("/me", methods=["GET"], strict_slashes=False)
def me():
    """Return the authenticated user's profile."""
    service = _auth_service()
    if service is not None:
        token = _bearer_token()
        if not token:
            return unauthorized("Missing authorization header")
        try:
            payload = decode_access_token(
                token, secret=current_app.config.get("JWT_SECRET_KEY")
            )
            user = service.get_user(payload["sub"])
        except (TokenError, AuthenticationError) as exc:
            return unauthorized(str(exc))
        return jsonify(
            {"message": "Current user info", "user": _serialize_service_user(user)}
        ), 200

    @auth_required
    def _protected_me():
        return jsonify(
            {"message": "Current user info", "user": serialize_user(current_user())}
        ), 200

    return _protected_me()
