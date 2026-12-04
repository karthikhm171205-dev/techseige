"""Care-Plans Blueprint for CareBridge"""

from flask import Blueprint, request, jsonify, current_app

care_plans_bp = Blueprint("care_plans", __name__)


@care_plans_bp.route("", methods=["GET"])
def list_care_plans():
    """List care plans for a patient."""
    patient_id = request.args.get("patient_id")
    return jsonify({
        "message": "List care plans endpoint - to be implemented with DB and auth",
        "patient_id": patient_id,
    }), 200


@care_plans_bp.route("", methods=["POST"])
def create_care_plan():
    """Create a new care plan."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "bad_request", "message": "JSON body required"}), 400

    # TODO: Implement care plan creation
    # - Store care plan with follow-up tasks
    # - Validate required fields
    # - Return created care plan ID

    return jsonify({
        "message": "Create care plan endpoint - to be implemented with DB integration",
        "patient_id": data.get("patient_id"),
    }), 201


@care_plans_bp.route("/<care_plan_id>", methods=["GET"])
def get_care_plan(care_plan_id):
    """Get a specific care plan."""
    # TODO: Implement with authorization
    return jsonify({
        "message": f"Get care plan {care_plan_id} endpoint - to be implemented with DB and auth",
        "care_plan_id": care_plan_id,
    }), 200


@care_plans_bp.route("/<care_plan_id>", methods=["PUT"])
def update_care_plan(care_plan_id):
    """Update a care plan."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "bad_request", "message": "JSON body required"}), 400

    # TODO: Implement update with validation
    return jsonify({
        "message": f"Update care plan {care_plan_id} endpoint - to be implemented with DB and auth",
        "care_plan_id": care_plan_id,
    }), 200