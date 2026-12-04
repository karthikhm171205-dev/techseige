"""Patients Blueprint for CareBridge"""

import re
from flask import Blueprint, request, jsonify, current_app

patients_bp = Blueprint("patients", __name__)

# Allowed fields for patient profile (whitelist for validation)
PATIENT_ALLOWED_FIELDS = {"full_name", "date_of_blood_type", "phone", "address", "emergency_contact"}


@patients_bp.route("", methods=["GET"], strict_slashes=False)
def list_patients():
    """List all patients (protected - requires authentication)."""
    # TODO: Implement with DB query and pagination
    # - Requires JWT authentication
    # - Return list of patient summaries
    return jsonify({
        "message": "List patients endpoint - to be implemented with DB and JWT",
        "patients": [],
        "count": 0,
    }), 200


@patients_bp.route("", methods=["POST"], strict_slashes=False)
def create_patient():
    """Create a new patient profile."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "bad_request", "message": "JSON body required"}), 400

    # Validate required fields
    if "full_name" not in data:
        return jsonify({"error": "validation_error", "message": "full_name is required"}), 400

    # Whitelist validation - only allow known fields
    unsafe_fields = set(data.keys()) - PATIENT_ALLOWED_FIELDS
    if unsafe_fields:
        return jsonify({
            "error": "validation_error",
            "message": f"Invalid fields: {', '.join(unsafe_fields)}",
        }), 400

    # TODO: Implement patient creation with DB storage
    # - Server-side validation of all fields
    # - Authorization check (only owner or caregiver can create)
    # - Hash sensitive data before storage
    # - Store in MongoDB

    # Placeholder response with generated ID format
    patient_id = f"patient_{hash(str(data)) % 10000:04d}"

    return jsonify({
        "message": "Patient created successfully",
        "patient_id": patient_id,
        "data": {k: v for k, v in data.items() if k in PATIENT_ALLOWED_FIELDS},
    }), 201


@patients_bp.route("/<patient_id>", methods=["GET"], strict_slashes=False)
def get_patient(patient_id):
    """Get a specific patient profile."""
    # Validate patient_id format
    if not re.match(r"^patient_[a-zA-Z0-9]+$", patient_id):
        return jsonify({"error": "not_found", "message": "Invalid patient ID format"}), 404

    # TODO: Implement with server-side authorization
    # - Enforce: caregivers can only access explicitly linked patients
    # - Enforce: patients can only access their own records
    # - Look up patient in MongoDB by ID

    return jsonify({
        "message": f"Patient {patient_id} retrieved",
        "patient_id": patient_id,
        "data": {
            "full_name": "Placeholder Name",
            "date_of_birth": None,
            "blood_type": None,
        },
    }), 200


@patients_bp.route("/<patient_id>", methods=["PUT"], strict_slashes=False)
def update_patient(patient_id):
    """Update a patient profile."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "bad_request", "message": "JSON body required"}), 400

    # Validate patient_id format
    if not re.match(r"^patient_[a-zA-Z0-9]+$", patient_id):
        return jsonify({"error": "not_found", "message": "Invalid patient ID format"}), 404

    # Whitelist validation
    unsafe_fields = set(data.keys()) - PATIENT_ALLOWED_FIELDS
    if unsafe_fields:
        return jsonify({
            "error": "validation_error",
            "message": f"Invalid fields: {', '.join(unsafe_fields)}",
        }), 400

    # TODO: Implement update with DB storage and authorization
    # - Validate fields
    # - Enforce authorization
    # - Update MongoDB document

    return jsonify({
        "message": f"Patient {patient_id} updated successfully",
        "patient_id": patient_id,
        "updated_fields": list(data.keys()),
    }), 200