"""Appointments Blueprint for CareBridge."""

from flask import Blueprint, jsonify, request

from api.common import (
    bad_request,
    body,
    forbidden,
    instant,
    missing_fields,
    not_found,
    parse_attachments,
    unknown_fields,
    valid_timezone,
)
from repo import (
    can_access_patient,
    get_db,
    object_id,
    oid_str,
    resolve_patient_scope,
    serialize_appointment,
    utcnow,
)
from security import auth_required, current_user

appointments_bp = Blueprint("appointments", __name__)

APPOINTMENT_FIELDS = {
    "patient_id",
    "title",
    "clinician_name",
    "location",
    "scheduled_at",
    "start_time",
    "timezone",
    "time_zone",
    "duration_minutes",
    "notes",
    "status",
    "attachments",
}
STATUS_VALUES = ("scheduled", "completed", "cancelled")


def _scheduled_at(data):
    return data.get("scheduled_at") or data.get("start_time")


def _timezone(data):
    return data.get("timezone") or data.get("time_zone") or "UTC"


@appointments_bp.route("", methods=["GET"], strict_slashes=False)
@auth_required
def list_appointments():
    """List appointments for patients the current user may access."""
    user = current_user()
    ids = resolve_patient_scope(user, request.args.get("patient_id"))
    if ids is None:
        return forbidden()
    docs = list(get_db().appointments.find({"patient_user_id": {"$in": ids}}))
    return jsonify(
        {
            "message": "Appointments retrieved",
            "appointments": [serialize_appointment(doc) for doc in docs],
            "count": len(docs),
        }
    ), 200


@appointments_bp.route("", methods=["POST"], strict_slashes=False)
@auth_required
def create_appointment():
    """Create an appointment for an authorized patient."""
    user = current_user()
    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, APPOINTMENT_FIELDS)
    if error:
        return error
    error = missing_fields(data, ("patient_id", "title"))
    if error:
        return error

    patient_id = object_id(data["patient_id"])
    if patient_id is None:
        return bad_request("patient_id is not a valid id")
    if not can_access_patient(user, patient_id):
        return forbidden()

    scheduled_at = instant(_scheduled_at(data))
    if scheduled_at is None:
        return bad_request("scheduled_at must be an ISO 8601 date-time")
    timezone = _timezone(data)
    if not valid_timezone(timezone):
        return bad_request("timezone must be a valid IANA time zone")
    duration = data.get("duration_minutes")
    if duration is not None and (
        not isinstance(duration, int) or not 1 <= duration <= 1440
    ):
        return bad_request("duration_minutes must be an integer between 1 and 1440")
    status = data.get("status") or "scheduled"
    if status not in STATUS_VALUES:
        return bad_request(f"status must be one of: {', '.join(STATUS_VALUES)}")

    now = utcnow()
    doc = {
        "patient_user_id": patient_id,
        "title": str(data["title"]).strip(),
        "scheduled_at": scheduled_at,
        "timezone": timezone,
        "status": status,
        "created_by": user["_id"],
        "created_at": now,
        "updated_at": now,
    }
    for key in ("clinician_name", "location", "notes"):
        if data.get(key):
            doc[key] = data[key]
    if duration is not None:
        doc["duration_minutes"] = duration
    if status == "cancelled":
        doc["cancelled_at"] = now
    if "attachments" in data:
        attachments, att_err = parse_attachments(
            data["attachments"], object_id_fn=object_id, now=now
        )
        if att_err:
            return bad_request(att_err)
        doc["attachments"] = attachments

    result = get_db().appointments.insert_one(doc)
    return jsonify(
        {
            "message": "Appointment created successfully",
            "appointment_id": oid_str(result.inserted_id),
        }
    ), 201


@appointments_bp.route("/<appointment_id>", methods=["GET"], strict_slashes=False)
@auth_required
def get_appointment(appointment_id):
    """Return one appointment when the current user is authorized."""
    user = current_user()
    target = object_id(appointment_id)
    if target is None:
        return not_found("Appointment not found")
    doc = get_db().appointments.find_one({"_id": target})
    if not doc:
        return not_found("Appointment not found")
    if not can_access_patient(user, doc["patient_user_id"]):
        return forbidden()
    return jsonify(
        {"message": "Appointment retrieved", "appointment": serialize_appointment(doc)}
    ), 200


@appointments_bp.route("/<appointment_id>", methods=["PUT"], strict_slashes=False)
@auth_required
def update_appointment(appointment_id):
    """Update or cancel an appointment."""
    user = current_user()
    target = object_id(appointment_id)
    if target is None:
        return not_found("Appointment not found")
    db = get_db()
    doc = db.appointments.find_one({"_id": target})
    if not doc:
        return not_found("Appointment not found")
    if not can_access_patient(user, doc["patient_user_id"]):
        return forbidden()

    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, APPOINTMENT_FIELDS - {"patient_id"})
    if error:
        return error

    updates = {}
    if "title" in data:
        if not str(data["title"]).strip():
            return bad_request("title must not be empty")
        updates["title"] = str(data["title"]).strip()
    scheduled = _scheduled_at(data)
    if scheduled is not None:
        parsed = instant(scheduled)
        if parsed is None:
            return bad_request("scheduled_at must be an ISO 8601 date-time")
        updates["scheduled_at"] = parsed
    if "timezone" in data or "time_zone" in data:
        timezone = _timezone(data)
        if not valid_timezone(timezone):
            return bad_request("timezone must be a valid IANA time zone")
        updates["timezone"] = timezone
    if "duration_minutes" in data:
        duration = data["duration_minutes"]
        if not isinstance(duration, int) or not 1 <= duration <= 1440:
            return bad_request("duration_minutes must be an integer between 1 and 1440")
        updates["duration_minutes"] = duration
    for key in ("clinician_name", "location", "notes"):
        if key in data:
            updates[key] = data[key]
    if "status" in data:
        if data["status"] not in STATUS_VALUES:
            return bad_request(f"status must be one of: {', '.join(STATUS_VALUES)}")
        updates["status"] = data["status"]
        if data["status"] == "cancelled":
            updates["cancelled_at"] = utcnow()
    now = utcnow()
    if "attachments" in data:
        attachments, att_err = parse_attachments(
            data["attachments"], object_id_fn=object_id, now=now
        )
        if att_err:
            return bad_request(att_err)
        updates["attachments"] = attachments

    updates["updated_at"] = now
    db.appointments.update_one({"_id": target}, {"$set": updates})
    return jsonify(
        {
            "message": "Appointment updated successfully",
            "appointment_id": oid_str(target),
        }
    ), 200


@appointments_bp.route("/<appointment_id>", methods=["DELETE"], strict_slashes=False)
@auth_required
def cancel_appointment(appointment_id):
    """Cancel an appointment (kept as a cancelled record)."""
    user = current_user()
    target = object_id(appointment_id)
    if target is None:
        return not_found("Appointment not found")
    db = get_db()
    doc = db.appointments.find_one({"_id": target})
    if not doc:
        return not_found("Appointment not found")
    if not can_access_patient(user, doc["patient_user_id"]):
        return forbidden()

    now = utcnow()
    db.appointments.update_one(
        {"_id": target},
        {
            "$set": {
                "status": "cancelled",
                "cancelled_at": now,
                "updated_at": now,
            }
        },
    )
    return jsonify(
        {
            "message": "Appointment cancelled successfully",
            "appointment_id": oid_str(target),
        }
    ), 200
