"""JWT, password hashing and request authentication helpers."""

from functools import wraps

from flask import jsonify
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    get_jwt_identity,
    jwt_required,
)
from werkzeug.security import check_password_hash, generate_password_hash

from repo import get_db, object_id

jwt = JWTManager()


def init_security(app):
    jwt.init_app(app)

    @jwt.unauthorized_loader
    def _missing(reason):
        return jsonify({"error": "unauthorized", "message": reason}), 401

    @jwt.invalid_token_loader
    def _invalid(reason):
        return jsonify({"error": "unauthorized", "message": reason}), 401

    @jwt.expired_token_loader
    def _expired(_header, _payload):
        return jsonify(
            {"error": "unauthorized", "message": "Token has expired"}
        ), 401

    @jwt.revoked_token_loader
    def _revoked(_header, _payload):
        return jsonify(
            {"error": "unauthorized", "message": "Token has been revoked"}
        ), 401


def hash_password(password):
    return generate_password_hash(password)


def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)


def issue_token(user):
    return create_access_token(
        identity=str(user["_id"]),
        additional_claims={
            "role": user["role"],
            "full_name": user.get("full_name", ""),
        },
    )


def current_user():
    """Return the authenticated user document, or ``None`` when unavailable."""
    user_id = object_id(get_jwt_identity())
    if user_id is None:
        return None
    user = get_db().users.find_one({"_id": user_id})
    if not user or not user.get("is_active", True):
        return None
    return user


def auth_required(view):
    """Require a valid JWT whose user still exists and is active."""

    @wraps(view)
    @jwt_required()
    def wrapper(*args, **kwargs):
        if current_user() is None:
            return jsonify(
                {"error": "unauthorized", "message": "User not found or inactive"}
            ), 401
        return view(*args, **kwargs)

    return wrapper
