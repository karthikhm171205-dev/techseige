"""MongoDB access helpers, serializers and patient authorization checks.

The API identifies a patient by their *user* id (``patients.user_id``), which is
also the ``patient_user_id`` stored on every patient-scoped collection.
"""

from datetime import datetime, timedelta, timezone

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


def serialize_attachments(items):
    result = []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        result.append(
            {
                "file_id": oid_str(item.get("file_id")),
                "filename": item.get("filename"),
                "content_type": item.get("content_type"),
                "url": item.get("url"),
                "size_bytes": item.get("size_bytes", 0),
                "uploaded_at": _iso(item.get("uploaded_at")),
            }
        )
    return result


def serialize_upload(doc):
    return {
        "file_id": oid_str(doc["_id"]),
        "id": oid_str(doc["_id"]),
        "patient_id": oid_str(doc.get("patient_user_id")),
        "category": doc.get("category", "other"),
        "filename": doc.get("filename"),
        "content_type": doc.get("content_type"),
        "size_bytes": doc.get("size_bytes", 0),
        "url": f"/api/uploads/{oid_str(doc['_id'])}",
        "uploaded_at": _iso(doc.get("created_at")),
    }


def serialize_user(doc):
    return {
        "id": oid_str(doc["_id"]),
        "name": doc.get("full_name"),
        "full_name": doc.get("full_name"),
        "email": doc.get("email"),
        "role": doc.get("role"),
        "is_active": doc.get("is_active", True),
    }


def generate_health_card_id(user_id):
    """Return a short portable Rural Health Card code for ``user_id`` (e.g. ``CB-1A2B3C``)."""
    raw = str(user_id or "")
    suffix = raw[-6:].upper() if len(raw) >= 6 else raw.upper().zfill(6)
    return f"CB-{suffix}"


def serialize_patient(doc):
    patient_id = oid_str(doc.get("user_id"))
    return {
        "id": patient_id,
        "patient_id": patient_id,
        "user_id": patient_id,
        "health_card_id": doc.get("health_card_id") or generate_health_card_id(patient_id),
        "full_name": doc.get("full_name"),
        "date_of_birth": doc.get("date_of_birth"),
        "gender": doc.get("gender"),
        "phone": doc.get("phone"),
        "village_town": doc.get("village_town"),
        "district": doc.get("district"),
        "phc_name": doc.get("phc_name"),
        "preferred_language": doc.get("preferred_language", "en"),
        "address": doc.get("address"),
        "blood_group": doc.get("blood_group"),
        "emergency_contact": doc.get("emergency_contact"),
        "medical_history": doc.get("medical_history", []),
        "allergies": doc.get("allergies", []),
        "attachments": serialize_attachments(doc.get("attachments", [])),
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
        "attachments": serialize_attachments(doc.get("attachments", [])),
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
        "attachments": serialize_attachments(doc.get("attachments", [])),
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
        "attachments": serialize_attachments(doc.get("attachments", [])),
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


def serialize_report(doc):
    caregiver_visible = bool(doc.get("caregiver_visible", True))
    return {
        "id": oid_str(doc["_id"]),
        "patient_id": oid_str(doc.get("patient_user_id")),
        "title": doc.get("title"),
        "report_type": doc.get("report_type"),
        "summary": doc.get("summary"),
        "findings": doc.get("findings"),
        "clinician_name": doc.get("clinician_name"),
        "facility": doc.get("facility"),
        "recorded_at": _iso(doc.get("recorded_at")),
        "timezone": doc.get("timezone"),
        "caregiver_visible": caregiver_visible,
        "hide_from_caregivers": not caregiver_visible,
        "notes": doc.get("notes"),
        "attachments": serialize_attachments(doc.get("attachments", [])),
        "created_by": oid_str(doc.get("created_by")),
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
    }


def serialize_access_log(doc, accessor=None, patient_name=None, access_count=None):
    data = {
        "id": oid_str(doc["_id"]),
        "patient_id": oid_str(doc.get("patient_user_id")),
        "patient_name": patient_name or doc.get("patient_name"),
        "accessor_id": oid_str(doc.get("accessor_user_id")),
        "accessor_name": accessor.get("full_name") if accessor else doc.get("accessor_name"),
        "accessor_email": accessor.get("email") if accessor else doc.get("accessor_email"),
        "accessor_role": doc.get("accessor_role"),
        "resource_type": doc.get("resource_type"),
        "resource_id": oid_str(doc.get("resource_id")),
        "access_mode": doc.get("access_mode"),
        "reason": doc.get("reason"),
        "accessed_at": _iso(doc.get("accessed_at")),
    }
    if access_count is not None:
        data["access_count"] = access_count
    return data


def can_access_patient(user, patient_user_id):
    """True when ``user`` is the patient, a doctor (direct access), or an active caregiver."""
    patient_id = object_id(patient_user_id)
    if user is None or patient_id is None:
        return False
    if user["_id"] == patient_id:
        return True
    role = user.get("role")
    if role == "doctor":
        return True
    if role != "caregiver":
        return False
    link = get_db().caregiver_links.find_one(
        {
            "patient_user_id": patient_id,
            "caregiver_user_id": user["_id"],
            "status": "active",
        }
    )
    return link is not None


def can_access_report(user, report_doc):
    """Enforce report-level visibility: doctors always see reports; caregivers need active link and caregiver_visible."""
    if user is None or report_doc is None:
        return False
    patient_id = report_doc.get("patient_user_id")
    if not can_access_patient(user, patient_id):
        return False
    role = user.get("role")
    if role in ("patient", "doctor"):
        return True
    if role == "caregiver":
        return bool(report_doc.get("caregiver_visible", True))
    return False


def accessible_patient_ids(user):
    """Patient user ids the current user may read."""
    role = user.get("role")
    if role == "patient":
        return [user["_id"]]
    if role == "doctor":
        db = get_db()
        user_docs = db.users.find({"role": "patient", "is_active": True}, {"_id": 1})
        ids = [doc["_id"] for doc in user_docs]
        seen = set(ids)
        for profile in db.patients.find({}, {"user_id": 1}):
            pid = profile.get("user_id")
            if pid is not None and pid not in seen:
                ids.append(pid)
                seen.add(pid)
        return ids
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


def record_access_log(user, patient_user_id, resource_type, resource_id=None, reason=None):
    """Record an audit log entry when a doctor or caregiver accesses patient data.

    Repeated identical views by the same accessor within 60 seconds update the
    existing entry's timestamp rather than flooding the audit log.
    """
    patient_id = object_id(patient_user_id)
    if user is None or patient_id is None:
        return None
    role = user.get("role")
    if user["_id"] == patient_id:
        mode = "self"
    elif role == "doctor":
        mode = "direct_doctor_override"
    else:
        mode = "explicit_caregiver_link"

    now = utcnow()
    res_oid = object_id(resource_id) if resource_id is not None else None
    dedupe_query: dict = {
        "patient_user_id": patient_id,
        "accessor_user_id": user["_id"],
        "resource_type": resource_type,
        "accessed_at": {"$gte": now - timedelta(seconds=60)},
    }
    if res_oid is not None:
        dedupe_query["resource_id"] = res_oid
    else:
        dedupe_query["resource_id"] = {"$exists": False}

    db = get_db()
    existing = db.access_logs.find_one(dedupe_query)
    if existing is not None:
        db.access_logs.update_one({"_id": existing["_id"]}, {"$set": {"accessed_at": now}})
        return existing["_id"]

    doc = {
        "patient_user_id": patient_id,
        "accessor_user_id": user["_id"],
        "accessor_role": role,
        "resource_type": resource_type,
        "access_mode": mode,
        "accessed_at": now,
    }
    if res_oid is not None:
        doc["resource_id"] = res_oid
    if reason:
        doc["reason"] = str(reason)[:500]
    return db.access_logs.insert_one(doc).inserted_id
