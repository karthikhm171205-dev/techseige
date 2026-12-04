"""Authentication Blueprint for CareBridge."""

import re

from flask import Blueprint, jsonify

from api.common import bad_request, body, conflict, missing_fields, unauthorized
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
ROLES = ("patient", "caregiver")


def _get_service() -> AuthService:
    """Return the configured auth service, falling back to the MongoDB one."""
    service = current_app.config.get("AUTH_SERVICE")
    return service if service is not None else AuthService()


def _get_jwt_secret() -> str:
    secret = current_app.config.get("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("JWT_SECRET_KEY is not configured")
    return secret


def _get_jwt_expires() -> int:
    return int(current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES", 3600))


def _error(error_type: str, message: str, status: int):
    return jsonify({"error": error_type, "message": message}), status


def _bearer_token():
    header = request.headers.get("Authorization", "")
    prefix = "Bearer "
    if not header.startswith(prefix):
        return None
    token = header[len(prefix):].strip()
    return token or None


def _serialize_user(user) -> dict:
    return {
        "id": str(user["_id"]),
        "name": user.get("full_name", ""),
        "email": user.get("email", ""),
        "role": user.get("role", ""),
    }


@auth_bp.route("/register", methods=["POST"], strict_slashes=False)
def register():
    """Register a new patient or caregiver account."""
    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = missing_fields(data, ("name", "email", "password", "role"))
    if error:
        return error

    email = str(data["email"]).strip().lower()
    if not EMAIL_RE.match(email):
        return bad_request("email must be a valid e-mail address")
    if data["role"] not in ROLES:
        return bad_request("role must be 'patient' or 'caregiver'")
    if len(str(data["password"])) < 8:
        return bad_request("password must be at least 8 characters")

    db = get_db()
    if db.users.find_one({"email": email}):
        return conflict("An account with this e-mail already exists")

    now = utcnow()
    doc = {
        "email": email,
        "password_hash": hash_password(str(data["password"])),
        "full_name": str(data["name"]).strip(),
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


@auth_bp.route("/me", methods=["GET"])
@auth_required
def me():
    """Return the authenticated user's profile."""
    return jsonify(
        {"message": "Current user info", "user": serialize_user(current_user())}
    ), 200
