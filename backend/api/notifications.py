"""Notifications Blueprint for CareBridge."""

from bson import ObjectId
from flask import Blueprint, jsonify, request

from api.common import (
    bad_request,
    body,
    forbidden,
    instant,
    missing_fields,
    not_found,
    unknown_fields,
    valid_timezone,
)
from care_workflow.reminders import generate_notifications
from repo import (
    can_access_patient,
    get_db,
    object_id,
    oid_str,
    resolve_patient_scope,
    serialize_notification,
    utcnow,
)
from security import auth_required, current_user

notifications_bp = Blueprint("notifications", __name__)

NOTIFICATION_FIELDS = {
    "patient_id",
    "type",
    "title",
    "message",
    "scheduled_for",
    "due_date",
    "timezone",
    "time_zone",
    "related_id",
    "related_entity_id",
    "status",
    "read",
    "is_read",
}
TYPE_VALUES = ("medication", "appointment", "care_plan", "follow_up")
STATUS_VALUES = ("pending", "read", "dismissed")


def _timezone(data):
    return data.get("timezone") or data.get("time_zone") or "UTC"


@notifications_bp.route("", methods=["GET"], strict_slashes=False)
@auth_required
def list_notifications():
    """List the current user's in-app notifications."""
    user = current_user()
    query = {"user_id": user["_id"]}

    status = request.args.get("status")
    if status:
        if status not in STATUS_VALUES:
            return bad_request(f"status must be one of: {', '.join(STATUS_VALUES)}")
        query["status"] = status

    notification_type = request.args.get("type")
    if notification_type:
        if notification_type not in TYPE_VALUES:
            return bad_request(f"type must be one of: {', '.join(TYPE_VALUES)}")
        query["type"] = notification_type

    patient_id = request.args.get("patient_id")
    if patient_id:
        target = object_id(patient_id)
        if target is None or not can_access_patient(user, target):
            return forbidden()
        query["patient_user_id"] = target

    docs = list(get_db().notifications.find(query).sort("scheduled_for", 1))
    return jsonify(
        {
            "message": "Notifications retrieved",
            "notifications": [serialize_notification(doc) for doc in docs],
            "count": len(docs),
        }
    ), 200


@notifications_bp.route("", methods=["POST"], strict_slashes=False)
@auth_required
def create_notification():
    """Create an in-app notification for the current user."""
    user = current_user()
    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, NOTIFICATION_FIELDS)
    if error:
        return error
    error = missing_fields(data, ("type", "title", "message"))
    if error:
        return error

    if data["type"] not in TYPE_VALUES:
        return bad_request(f"type must be one of: {', '.join(TYPE_VALUES)}")

    if data.get("patient_id"):
        patient_id = object_id(data["patient_id"])
        if patient_id is None:
            return bad_request("patient_id is not a valid id")
    elif user.get("role") == "patient":
        patient_id = user["_id"]
    else:
        return bad_request("patient_id is required for a caregiver")
    if not can_access_patient(user, patient_id):
        return forbidden()

    scheduled_for = instant(data.get("scheduled_for") or data.get("due_date"))
    if data.get("scheduled_for") or data.get("due_date"):
        if scheduled_for is None:
            return bad_request("scheduled_for must be an ISO 8601 date-time")
    else:
        scheduled_for = utcnow()

    timezone = _timezone(data)
    if not valid_timezone(timezone):
        return bad_request("timezone must be a valid IANA time zone")
    status = data.get("status") or "pending"
    if status not in STATUS_VALUES:
        return bad_request(f"status must be one of: {', '.join(STATUS_VALUES)}")
    related_id = object_id(data.get("related_id") or data.get("related_entity_id"))
    if related_id is None:
        related_id = ObjectId()

    now = utcnow()
    doc = {
        "user_id": user["_id"],
        "patient_user_id": patient_id,
        "type": data["type"],
        "title": str(data["title"]).strip(),
        "message": str(data["message"]).strip(),
        "related_id": related_id,
        "scheduled_for": scheduled_for,
        "timezone": timezone,
        "status": status,
        "created_at": now,
        "updated_at": now,
    }
    if status == "read":
        doc["read_at"] = now

    result = get_db().notifications.insert_one(doc)
    return jsonify(
        {
            "message": "Notification created successfully",
            "notification_id": oid_str(result.inserted_id),
        }
    ), 201


@notifications_bp.route("/<notification_id>", methods=["GET"], strict_slashes=False)
@auth_required
def get_notification(notification_id):
    """Return one of the current user's notifications."""
    user = current_user()
    target = object_id(notification_id)
    if target is None:
        return not_found("Notification not found")
    doc = get_db().notifications.find_one({"_id": target})
    if not doc:
        return not_found("Notification not found")
    if doc.get("user_id") != user["_id"]:
        return forbidden()
    return jsonify(
        {
            "message": "Notification retrieved",
            "notification": serialize_notification(doc),
        }
    ), 200


@notifications_bp.route("/<notification_id>", methods=["PUT"], strict_slashes=False)
@auth_required
def update_notification(notification_id):
    """Mark a notification read/unread or update its content."""
    user = current_user()
    target = object_id(notification_id)
    if target is None:
        return not_found("Notification not found")
    db = get_db()
    doc = db.notifications.find_one({"_id": target})
    if not doc:
        return not_found("Notification not found")
    if doc.get("user_id") != user["_id"]:
        return forbidden()

    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, NOTIFICATION_FIELDS - {"patient_id", "type"})
    if error:
        return error

    now = utcnow()
    updates = {}
    if "title" in data:
        if not str(data["title"]).strip():
            return bad_request("title must not be empty")
        updates["title"] = str(data["title"]).strip()
    if "message" in data:
        if not str(data["message"]).strip():
            return bad_request("message must not be empty")
        updates["message"] = str(data["message"]).strip()
    scheduled = data.get("scheduled_for") or data.get("due_date")
    if scheduled is not None:
        parsed = instant(scheduled)
        if parsed is None:
            return bad_request("scheduled_for must be an ISO 8601 date-time")
        updates["scheduled_for"] = parsed
    if "timezone" in data or "time_zone" in data:
        timezone = _timezone(data)
        if not valid_timezone(timezone):
            return bad_request("timezone must be a valid IANA time zone")
        updates["timezone"] = timezone

    read = data.get("read", data.get("is_read"))
    if read is not None:
        status = "read" if read else "pending"
    else:
        status = data.get("status")
    if status is not None:
        if status not in STATUS_VALUES:
            return bad_request(f"status must be one of: {', '.join(STATUS_VALUES)}")
        updates["status"] = status
        if status == "read":
            updates["read_at"] = now
        else:
            db.notifications.update_one({"_id": target}, {"$unset": {"read_at": ""}})

    updates["updated_at"] = now
    db.notifications.update_one({"_id": target}, {"$set": updates})
    return jsonify(
        {
            "message": "Notification updated successfully",
            "notification_id": oid_str(target),
        }
    ), 200


@notifications_bp.route("/<notification_id>", methods=["DELETE"], strict_slashes=False)
@auth_required
def dismiss_notification(notification_id):
    """Dismiss one of the current user's notifications."""
    user = current_user()
    target = object_id(notification_id)
    if target is None:
        return not_found("Notification not found")
    db = get_db()
    doc = db.notifications.find_one({"_id": target})
    if not doc:
        return not_found("Notification not found")
    if doc.get("user_id") != user["_id"]:
        return forbidden()

    now = utcnow()
    db.notifications.update_one(
        {"_id": target},
        {"$set": {"status": "dismissed", "updated_at": now}},
    )
    return jsonify(
        {
            "message": "Notification dismissed successfully",
            "notification_id": oid_str(target),
        }
    ), 200


@notifications_bp.route("/evaluate", methods=["POST"], strict_slashes=False)
@auth_required
def evaluate_reminders():
    """Evaluate upcoming, due, and overdue reminders across accessible patients."""
    user = current_user()
    data = body() or {}
    requested = data.get("patient_id") or request.args.get("patient_id")
    ids = resolve_patient_scope(user, requested)
    if ids is None:
        return forbidden()

    now_raw = data.get("now")
    if now_raw:
        now = instant(now_raw)
        if now is None:
            return bad_request("now must be an ISO 8601 date-time")
    else:
        now = utcnow()

    db = get_db()
    all_reminders = []
    for pid in ids:
        meds = list(db.medications.find({"patient_user_id": pid}))
        appts = list(db.appointments.find({"patient_user_id": pid}))
        follow_ups = list(db.follow_ups.find({"patient_user_id": pid}))
        items = generate_notifications(
            {
                "medications": meds,
                "appointments": appts,
                "follow_ups": follow_ups,
            },
            now,
        )
        for item in items:
            item["patient_id"] = oid_str(pid)
        all_reminders.extend(items)

    return jsonify(
        {
            "message": "Reminders evaluated",
            "reminders": all_reminders,
            "count": len(all_reminders),
        }
    ), 200
