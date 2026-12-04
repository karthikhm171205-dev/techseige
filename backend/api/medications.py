"""Medications Blueprint for CareBridge."""

from flask import Blueprint, jsonify, request

from api.common import (
    bad_request,
    body,
    forbidden,
    missing_fields,
    not_found,
    parse_attachments,
    unknown_fields,
    valid_clock,
    valid_date,
    valid_timezone,
)
from repo import (
    can_access_patient,
    get_db,
    object_id,
    oid_str,
    resolve_patient_scope,
    serialize_medication,
    utcnow,
)
from security import auth_required, current_user

medications_bp = Blueprint("medications", __name__)

MEDICATION_FIELDS = {
    "patient_id",
    "name",
    "dosage_text",
    "dosage",
    "frequency_text",
    "frequency",
    "schedule_times",
    "time_of_day",
    "start_date",
    "end_date",
    "timezone",
    "time_zone",
    "instructions",
    "status",
    "attachments",
}
STATUS_VALUES = ("active", "stopped")


def _schedule_times(data):
    times = data.get("schedule_times")
    if times is None and data.get("time_of_day"):
        times = [data["time_of_day"]]
    return times


def _timezone(data):
    return data.get("timezone") or data.get("time_zone") or "UTC"


@medications_bp.route("", methods=["GET"], strict_slashes=False)
@auth_required
def list_medications():
    """List medications for patients the current user may access."""
    user = current_user()
    ids = resolve_patient_scope(user, request.args.get("patient_id"))
    if ids is None:
        return forbidden()
    docs = list(get_db().medications.find({"patient_user_id": {"$in": ids}}))
    return jsonify(
        {
            "message": "Medications retrieved",
            "medications": [serialize_medication(doc) for doc in docs],
            "count": len(docs),
        }
    ), 200


@medications_bp.route("", methods=["POST"], strict_slashes=False)
@auth_required
def create_medication():
    """Create a medication schedule for an authorized patient."""
    user = current_user()
    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, MEDICATION_FIELDS)
    if error:
        return error
    error = missing_fields(data, ("patient_id", "name"))
    if error:
        return error

    patient_id = object_id(data["patient_id"])
    if patient_id is None:
        return bad_request("patient_id is not a valid id")
    if not can_access_patient(user, patient_id):
        return forbidden()

    dosage = data.get("dosage_text") or data.get("dosage")
    if not dosage:
        return bad_request("dosage_text is required")
    times = _schedule_times(data)
    if not isinstance(times, list) or not times:
        return bad_request("schedule_times must be a non-empty list of HH:MM")
    if any(not valid_clock(value) for value in times):
        return bad_request("schedule_times values must be HH:MM")
    timezone = _timezone(data)
    if not valid_timezone(timezone):
        return bad_request("timezone must be a valid IANA time zone")
    start_date = data.get("start_date") or utcnow().date().isoformat()
    if not valid_date(start_date):
        return bad_request("start_date must be YYYY-MM-DD")
    if "end_date" in data and not valid_date(data["end_date"]):
        return bad_request("end_date must be YYYY-MM-DD")
    status = data.get("status") or "active"
    if status not in STATUS_VALUES:
        return bad_request(f"status must be one of: {', '.join(STATUS_VALUES)}")

    now = utcnow()
    doc = {
        "patient_user_id": patient_id,
        "name": str(data["name"]).strip(),
        "dosage_text": str(dosage).strip(),
        "schedule_times": times,
        "start_date": start_date,
        "timezone": timezone,
        "status": status,
        "created_by": user["_id"],
        "created_at": now,
        "updated_at": now,
    }
    for key, value in (
        ("frequency_text", data.get("frequency_text") or data.get("frequency")),
        ("end_date", data.get("end_date")),
        ("instructions", data.get("instructions")),
    ):
        if value:
            doc[key] = value
    if "attachments" in data:
        attachments, att_err = parse_attachments(
            data["attachments"], object_id_fn=object_id, now=now
        )
        if att_err:
            return bad_request(att_err)
        doc["attachments"] = attachments

    result = get_db().medications.insert_one(doc)
    return jsonify(
        {
            "message": "Medication created successfully",
            "medication_id": oid_str(result.inserted_id),
        }
    ), 201


@medications_bp.route("/<medication_id>", methods=["GET"], strict_slashes=False)
@auth_required
def get_medication(medication_id):
    """Return one medication when the current user is authorized."""
    user = current_user()
    target = object_id(medication_id)
    if target is None:
        return not_found("Medication not found")
    doc = get_db().medications.find_one({"_id": target})
    if not doc:
        return not_found("Medication not found")
    if not can_access_patient(user, doc["patient_user_id"]):
        return forbidden()
    return jsonify(
        {"message": "Medication retrieved", "medication": serialize_medication(doc)}
    ), 200


@medications_bp.route("/<medication_id>", methods=["PUT"], strict_slashes=False)
@auth_required
def update_medication(medication_id):
    """Update a medication the current user is authorized to access."""
    user = current_user()
    target = object_id(medication_id)
    if target is None:
        return not_found("Medication not found")
    db = get_db()
    doc = db.medications.find_one({"_id": target})
    if not doc:
        return not_found("Medication not found")
    if not can_access_patient(user, doc["patient_user_id"]):
        return forbidden()

    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, MEDICATION_FIELDS - {"patient_id"})
    if error:
        return error

    updates = {}
    if "name" in data:
        if not str(data["name"]).strip():
            return bad_request("name must not be empty")
        updates["name"] = str(data["name"]).strip()
    dosage = data.get("dosage_text") or data.get("dosage")
    if dosage:
        updates["dosage_text"] = str(dosage).strip()
    frequency = data.get("frequency_text") or data.get("frequency")
    if frequency:
        updates["frequency_text"] = frequency
    times = _schedule_times(data)
    if times is not None:
        if not isinstance(times, list) or not times:
            return bad_request("schedule_times must be a non-empty list of HH:MM")
        if any(not valid_clock(value) for value in times):
            return bad_request("schedule_times values must be HH:MM")
        updates["schedule_times"] = times
    if "start_date" in data:
        if not valid_date(data["start_date"]):
            return bad_request("start_date must be YYYY-MM-DD")
        updates["start_date"] = data["start_date"]
    if "end_date" in data:
        if not valid_date(data["end_date"]):
            return bad_request("end_date must be YYYY-MM-DD")
        updates["end_date"] = data["end_date"]
    if "timezone" in data or "time_zone" in data:
        timezone = _timezone(data)
        if not valid_timezone(timezone):
            return bad_request("timezone must be a valid IANA time zone")
        updates["timezone"] = timezone
    if "instructions" in data:
        updates["instructions"] = data["instructions"]
    if "status" in data:
        if data["status"] not in STATUS_VALUES:
            return bad_request(f"status must be one of: {', '.join(STATUS_VALUES)}")
        updates["status"] = data["status"]
    now = utcnow()
    if "attachments" in data:
        attachments, att_err = parse_attachments(
            data["attachments"], object_id_fn=object_id, now=now
        )
        if att_err:
            return bad_request(att_err)
        updates["attachments"] = attachments

    updates["updated_at"] = now
    db.medications.update_one({"_id": target}, {"$set": updates})
    return jsonify(
        {"message": "Medication updated successfully", "medication_id": oid_str(target)}
    ), 200


@medications_bp.route("/<medication_id>", methods=["DELETE"], strict_slashes=False)
@auth_required
def delete_medication(medication_id):
    """Delete a medication the current user is authorized to access."""
    user = current_user()
    target = object_id(medication_id)
    if target is None:
        return not_found("Medication not found")
    db = get_db()
    doc = db.medications.find_one({"_id": target})
    if not doc:
        return not_found("Medication not found")
    if not can_access_patient(user, doc["patient_user_id"]):
        return forbidden()

    db.medications.delete_one({"_id": target})
    return jsonify(
        {"message": "Medication deleted successfully", "medication_id": oid_str(target)}
    ), 200
