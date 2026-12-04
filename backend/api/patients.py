"""Patients Blueprint for CareBridge"""

from flask import Blueprint, request, jsonify, current_app

patients_bp = Blueprint("patients", __name__)


@patients_bp.route("", methods=["GET"])
def list_patients():
    """List all patients (protected - requires authentication)."""
    return jsonify({
        "message": "List patients endpoint - to be implemented with DB and auth",
    }), 200


@patients_bp.route("", methods=["POST"])
def create_patient():
    """Create a new patient profile."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "bad_request", "message": "JSON body required"}), 400

    # TODO: Implement patient creation with validation
    # - Server-side validation
    # - Authorization check (only owner or caregiver can create)
    # - Store in MongoDB

    return jsonify({
        "message": "Create patient endpoint - to be implemented with DB integration",
        "patient_id": "placeholder-id",
    }), 201


@patients_bp.route("/<patient_id>", methods=["GET"])
def get_patient(patient_id):
    """Get a specific patient profile."""
    # TODO: Implement with server-side authorization
    # - Enforce: caregivers can only access explicitly linked patients
    # - Enforce: patients can only access their own records
    return jsonify({
        "message": f"Get patient {patient_id} endpoint - to be implemented with DB and auth",
        "patient_id": patient_id,
    }), 200


@patients_bp.route("/<patient_id>", methods=["PUT"])
def update_patient(patient_id):
    """Update a patient profile."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "bad_request", "message": "JSON body required"}), 400

    # TODO: Implement update with validation and authorization
    return jsonify({
        "message": f"Update patient {patient_id} endpoint - to be implemented with DB and auth",
        "patient_id": patient_id,
    }), 200