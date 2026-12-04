"""Caregivers Blueprint for CareBridge"""

from flask import Blueprint, request, jsonify, current_app

from auth.service import AuthService
from auth.tokens import create_access_token, decode_access_token
from database.collections import CAREGIVER_LINKS
from database.connection import get_database
from bson import ObjectId

caregivers_bp = Blueprint("caregivers", __name__)

_authorization_service = AuthService()


def _get_current_user():
    """Extract and verify the authenticated user from the Bearer token."""
    header = request.headers.get("Authorization", "")
    prefix = "Bearer "
    if not header.startswith(prefix):
        return None, "Missing bearer token", 401
    token = header[len(prefix):].strip()
    try:
        payload = decode_access_token(token)
    except Exception:
        return None, "Invalid token", 401
    user_id = payload.get("sub")
    if not user_id:
        return None, "Invalid token payload", 401
    user = _authorization_service.get_user(user_id)
    return user, None, None


def _require_patient():
    """Require that the authenticated user has the 'patient' role."""
    user, error_msg, status_code = _get_current_user()
    if user is None:
        return None, error_msg, status_code
    if user.get("role") != "patient":
        return None, "Only a patient can assign/revoke caregivers", 403
    return user, None, None


def _careward_link_collection():
    """Return the caregiver_links collection."""
    return get_database()[CAREGIVER_LINKS]


@caregivers_bp.route("", methods=["GET"])
def list_caregivers():
    """List caregivers linked to a patient."""
    user, _, _ = _require_patient()
    if user is None:
        return jsonify({"error": "unauthorized", "message": "Authentication required"}), 401

    patient_id = request.args.get("patient_id") or str(user["_id"])
    links = list(
        _careward_link_collection().find({"patient_id": patient_id})
    )
    caregivers = [
        {"_id": str(link.get("caregiver_id")), "email": link.get("caregiver_email")}
        for link in links
    ]
    return jsonify({"caregivers": caregivers}), 200


@caregivers_bp.route("", methods=["POST"])
def assign_caregiver():
    """Assign a caregiver to the authenticated patient."""
    user, _, _ = _require_patient()
    if user is None:
        return jsonify({"error": "unauthorized", "message": "Authentication required"}), 401

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "bad_request", "message": "JSON body required"}), 400

    caregiver_email = data.get("caregiver_email")
    if not caregiver_email or not isinstance(caregiver_email, str):
        return jsonify({"error": "bad_request", "message": "caregiver_email is required"}), 400

    caregiver_email = caregiver_email.strip().lower()

    # Look up the caregiver user by email
    from auth.repository import UserRepository
    repo = UserRepository()
    caregiver_user = repo.find_by_email(caregiver_email)
    if caregiver_user is None:
        return jsonify({"error": "not_found", "message": "Caregiver user not found"}), 404
    if caregiver_user.get("role") != "caregiver":
        return jsonify({"error": "bad_request", "message": "User is not a caregiver"}), 400
    if not caregiver_user.get("is_active", True):
        return jsonify({"error": "bad_request", "message": "Caregiver account is inactive"}), 400

    # Insert the link into caregiver_links collection
    link_doc = {
        "patient_id": str(user["_id"]),
        "caregiver_id": str(caregiver_user["_id"]),
        "caregiver_email": caregiver_email,
        "created_at": user.get("created_at"),
    }
    _careward_link_collection().insert_one(link_doc)

    return jsonify({
        "message": "Caregiver assigned successfully",
        "patient_id": str(user["_id"]),
        "caregiver_id": str(caregiver_user["_id"]),
    }), 201


@caregivers_bp.route("/revoke", methods=["POST"])
def revoke_caregiver():
    """Revoke caregiver access for the authenticated patient."""
    user, _, _ = _require_patient()
    if user is None:
        return jsonify({"error": "unauthorized", "message": "Authentication required"}), 401

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "bad_request", "message": "JSON body required"}), 400

    caregiver_email = data.get("caregiver_email")
    if not caregiver_email or not isinstance(caregiver_email, str):
        return jsonify({"error": "bad_request", "message": "caregiver_email is required"}), 400

    caregiver_email = caregiver_email.strip().lower()

    # Remove the link from caregiver_links collection
    result = _careward_link_collection().delete_one(
        {"patient_id": str(user["_id"]), "caregiver_email": caregiver_email}
    )
    if result.deleted_count == 0:
        return jsonify({"error": "not_found", "message": "Caregiver link not found"}), 404

    return jsonify({
        "message": "Caregiver access revoked successfully",
        "patient_id": str(user["_id"]),
        "caregiver_email": caregiver_email,
    }), 200