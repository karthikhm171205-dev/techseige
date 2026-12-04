"""Authentication Blueprint for CareBridge."""

from flask import Blueprint, current_app, jsonify, request

from auth.service import (
    AuthenticationError,
    AuthService,
    ConflictError,
    ValidationError,
)
from auth.tokens import TokenError, create_access_token, decode_access_token

auth_bp = Blueprint("auth", __name__)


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
    """Register a new user."""
    data = request.get_json(silent=True)
    if data is None:
        return _error("bad_request", "JSON body required", 400)
    try:
        user = _get_service().register(data)
    except ValidationError as exc:
        return _error("bad_request", str(exc), 400)
    except ConflictError as exc:
        return _error("conflict", str(exc), 409)
    return jsonify({
        "message": "User registered successfully",
        "user_id": str(user["_id"]),
        "role": user["role"],
    }), 201


@auth_bp.route("/login", methods=["POST"], strict_slashes=False)
def login():
    """Login and issue a JWT access token."""
    data = request.get_json(silent=True)
    if data is None:
        return _error("bad_request", "JSON body required", 400)
    try:
        user = _get_service().login(data)
    except ValidationError as exc:
        return _error("bad_request", str(exc), 400)
    except AuthenticationError as exc:
        return _error("unauthorized", str(exc), 401)

    token = create_access_token(
        str(user["_id"]),
        user["role"],
        secret=_get_jwt_secret(),
        expires_seconds=_get_jwt_expires(),
    )
    return jsonify({"message": "Login successful", "token": token}), 200


@auth_bp.route("/me", methods=["GET"], strict_slashes=False)
def me():
    """Return the current user for a valid Bearer token."""
    token = _bearer_token()
    if not token:
        return _error("unauthorized", "Missing bearer token", 401)
    try:
        payload = decode_access_token(token, secret=_get_jwt_secret())
    except TokenError as exc:
        return _error("unauthorized", str(exc), 401)
    try:
        user = _get_service().get_user(payload.get("sub"))
    except AuthenticationError as exc:
        return _error("unauthorized", str(exc), 401)
    return jsonify({
        "message": "Current user info",
        "user": _serialize_user(user),
    }), 200
