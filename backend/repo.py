"""MongoDB access helpers, serializers and patient authorization checks.

The API identifies a patient by their *user* id (``patients.user_id``), which is
also the ``patient_user_id`` stored on every patient-scoped collection.
"""

from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from flask import current_app

from care_workflow.timeutil import utc_iso


def get_db():
    """Return the configured database (tests inject ``app.config['DB']``)."""
    db = current_app.config.get("DB")
    if db is not None:
        return db
    if "carebridge_db" not in current_app.extensions:
        from database.connection import get_database

        current_app.extensions["carebridge_db"] = get_database()
    return current_app.extensions["carebridge_db"]


def utcnow():
    return datetime.now(timezone.utc)


def object_id(value):
    """Convert a value to ``ObjectId``, or return ``None`` when it is invalid."""
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(str(value))
    except (InvalidId, TypeError, ValueError):
        return None


def oid_str(value):
    return str(value) if value is not None else None


def _iso(value):
    return utc_iso(value) if value is not None else None


def serialize_user(doc):
    return {
        "id": oid_str(doc["_id"]),
        "full_name": doc.get("full_name"),
        "email": doc.get("email"),
        "role": doc.get("role"),
        "is_active": doc.get("is_active", True),
    }


def serialize_patient(doc):
    patient_id = oid_str(doc.get("user_id"))
    return {
        "id": patient_id,
        "patient_id": patient_id,
        "user_id": patient_id,
        "full_name": doc.get("full_name"),
        "date_of_birth": doc.get("date_of_birth"),
        "gender": doc.get("gender"),
        "phone": doc.get("phone"),
        "address": doc.get("address"),
        "blood_group": doc.get("blood_group"),
        "emergency_contact": doc.get("emergency_contact"),
        "medical_history": doc.get("medical_history", []),
        "allergies": doc.get("allergies", []),
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
    }


def serialize_medication(doc):
    return {
        "id": oid_str(doc["_id"]),
        "patient_id": oid_str(doc.get("patient_user_id")),
        "name": doc.get("name"),
        "dosage_text": doc.get("dosage_text"),
        "frequency_text": doc.get("frequency_text"),
        "schedule_times": doc.get("schedule_times", []),
        "start_date": doc.get("start_date"),
        "end_date": doc.get("end_date"),
        "timezone": doc.get("timezone"),
        "instructions": doc.get("instructions"),
        "status": doc.get("status"),
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
    }


def serialize_appointment(doc):
    return {
        "id": oid_str(doc["_id"]),
        "patient_id": oid_str(doc.get("patient_user_id")),
        "title": doc.get("title"),
        "clinician_name": doc.get("clinician_name"),
        "location": doc.get("location"),
        "scheduled_at": _iso(doc.get("scheduled_at")),
        "timezone": doc.get("timezone"),
        "duration_minutes": doc.get("duration_minutes"),
        "notes": doc.get("notes"),
        "status": doc.get("status"),
        "cancelled_at": _iso(doc.get("cancelled_at")),
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
    }


def serialize_care_plan(doc):
    return {
        "id": oid_str(doc["_id"]),
        "patient_id": oid_str(doc.get("patient_user_id")),
        "title": doc.get("title"),
        "description": doc.get("description"),
        "status": doc.get("status"),
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
    }


def serialize_follow_up(doc):
    return {
        "id": oid_str(doc["_id"]),
        "care_plan_id": oid_str(doc.get("care_plan_id")),
        "patient_id": oid_str(doc.get("patient_user_id")),
        "title": doc.get("title"),
        "notes": doc.get("notes"),
        "due_at": _iso(doc.get("due_at")),
        "timezone": doc.get("timezone"),
        "status": doc.get("status"),
        "completed_at": _iso(doc.get("completed_at")),
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
    }


def serialize_notification(doc):
    return {
        "id": oid_str(doc["_id"]),
        "type": doc.get("type"),
        "title": doc.get("title"),
        "message": doc.get("message"),
        "related_id": oid_str(doc.get("related_id")),
        "scheduled_for": _iso(doc.get("scheduled_for")),
        "timezone": doc.get("timezone"),
        "status": doc.get("status"),
        "read": doc.get("status") == "read",
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
    }


def can_access_patient(user, patient_user_id):
    """True when ``user`` is the patient or an active caregiver for them."""
    patient_id = object_id(patient_user_id)
    if user is None or patient_id is None:
        return False
    if user["_id"] == patient_id:
        return True
    if user.get("role") != "caregiver":
        return False
    link = get_db().caregiver_links.find_one(
        {
            "patient_user_id": patient_id,
            "caregiver_user_id": user["_id"],
            "status": "active",
        }
    )
    return link is not None


def accessible_patient_ids(user):
    """Patient user ids the current user may read."""
    if user.get("role") == "patient":
        return [user["_id"]]
    links = get_db().caregiver_links.find(
        {"caregiver_user_id": user["_id"], "status": "active"}
    )
    return [link["patient_user_id"] for link in links]


def resolve_patient_scope(user, requested):
    """Return readable patient ids, or ``None`` when access is denied."""
    if requested:
        patient_id = object_id(requested)
        if patient_id is None or not can_access_patient(user, patient_id):
            return None
        return [patient_id]
    return accessible_patient_ids(user)
