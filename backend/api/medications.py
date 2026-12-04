"""Medications Blueprint for CareBridge"""

import re
from flask import Blueprint, request, jsonify, current_app

medications_bp = Blueprint("medications", __name__)

# Allowed fields for medication schedule (whitelist for validation)
MEDICATION_ALLOWED_FIELDS = {
    "medication_name",
    "dosage",
    "frequency",
    "time_of_day",
    "time_zone",
    "start_date",
    "end_date",
    "as_needed",
    "instructions",
}


@medications_bp.route("", methods=["GET"], strict_slashes=False)
def list_medications():
    """List medications for a patient (protected - requires authentication)."""
    patient_id = request.args.get("patient_id")
    # TODO: Implement with DB query and pagination
    # - Requires JWT authentication
    # - Filter by patient_id if provided
    # - Return list of medication summaries
    return jsonify({
        "message": "List medications endpoint - to be implemented with DB and JWT",
        "patient_id": patient_id,
        "medications": [],
        "count": 0,
    }), 200


@medications_bp.route("", methods=["POST"], strict_slashes=False)
def create_medication():
    """Create a new medication schedule."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "bad_request", "message": "JSON body required"}), 400

    # Validate required fields
    if "medication_name" not in data:
        return jsonify({"error": "validation_error", "message": "medication_name is required"}), 400

    # Whitelist validation - only allow known fields
    unsafe_fields = set(data.keys()) - MEDICATION_ALLOWED_FIELDS
    if unsafe_fields:
        return jsonify({
            "error": "validation_error",
            "message": f"Invalid fields: {', '.join(unsafe_fields)}",
        }), 400

    # TODO: Implement medication creation with DB storage
    # - Store schedule with explicit time zone
    # - Server-side validation of all fields
    # - Authorization check (only owner or caregiver can create)
    # - Validate time_zone format
    # - Store in MongoDB

    # Placeholder response with generated ID format
    medication_id = f"med_{hash(str(data)) % 100000:05d}"

    return jsonify({
        "message": "Medication created successfully",
        "medication_id": medication_id,
        "patient_id": data.get("patient_id"),
        "data": {k: v for k, v in data.items() if k in MEDICATION_ALLOWED_FIELDS},
    }), 201


@medications_bp.route("/<medication_id>", methods=["GET"], strict_slashes=False)
def get_medication(medication_id):
    """Get a specific medication."""
    # Validate medication_id format
    if not re.match(r"^med_[a-zA-Z0-9]+$", medication_id):
        return jsonify({"error": "not_found", "message": "Invalid medication ID format"}), 404

    # TODO: Implement with server-side authorization
    # - Enforce: caregivers can only access explicitly linked medications
    # - Enforce: patients can only access their own medications
    # - Look up medication in MongoDB by ID

    return jsonify({
        "message": f"Medication {medication_id} retrieved",
        "medication_id": medication_id,
        "data": {
            "medication_name": "Placeholder Medication",
            "dosage": None,
            "frequency": None,
        },
    }), 200


@medications_bp.route("/<medication_id>", methods=["PUT"], strict_slashes=False)
def update_medication(medication_id):
    """Update a medication."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "bad_request", "message": "JSON body required"}), 400

    # Validate medication_id format
    if not re.match(r"^med_[a-zA-Z0-9]+$", medication_id):
        return jsonify({"error": "not_found", "message": "Invalid medication ID format"}), 404

    # Whitelist validation
    unsafe_fields = set(data.keys()) - MEDICATION_ALLOWED_FIELDS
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
        "message": f"Medication {medication_id} updated successfully",
        "medication_id": medication_id,
        "updated_fields": list(data.keys()),
    }), 200


@medications_bp.route("/<medication_id>", methods=["DELETE"], strict_slashes=False)
def delete_medication(medication_id):
    """Delete/ cancel a medication."""
    # Validate medication_id format
    if not re.match(r"^med_[a-zA-Z0-9]+$", medication_id):
        return jsonify({"error": "not_found", "message": "Invalid medication ID format"}), 404

    # TODO: Implement deletion with authorization
    # - Enforce: caregivers can only delete explicitly linked medications
    # - Enforce: patients can only delete their own medications
    # - Remove from MongoDB

    return jsonify({
        "message": f"Medication {medication_id} cancelled/deleted successfully",
        "medication_id": medication_id,
    }), 200