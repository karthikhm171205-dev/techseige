"""Medical Reports Blueprint for CareBridge.

Supports role-based report visibility:
- Patients see and manage all of their own reports and may toggle whether a
  report is visible to linked caregivers.
- Caregivers can view reports ONLY for patients who explicitly authorized them
  AND only when ``caregiver_visible`` is True.
- Doctors have direct clinical access to all patient reports without requiring
  prior patient permission, and cannot be hidden from via ``caregiver_visible``.
  Every direct doctor view is recorded in ``access_logs``.
"""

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
    can_access_report,
    get_db,
    object_id,
    oid_str,
    record_access_log,
    resolve_patient_scope,
    serialize_access_log,
    serialize_report,
    utcnow,
)
from security import auth_required, current_user

reports_bp = Blueprint("reports", __name__)

REPORT_FIELDS = {
    "patient_id",
    "title",
    "report_type",
    "summary",
    "findings",
    "clinician_name",
    "facility",
    "recorded_at",
    "timezone",
    "time_zone",
    "caregiver_visible",
    "hide_from_caregivers",
    "notes",
    "attachments",
}
REPORT_TYPE_VALUES = (
    "lab",
    "imaging",
    "clinical_note",
    "discharge_summary",
    "vitals",
    "other",
)


def _timezone(data):
    return data.get("timezone") or data.get("time_zone") or "UTC"


def _resolve_caregiver_visible(data, default=True):
    if "caregiver_visible" in data:
        if not isinstance(data["caregiver_visible"], bool):
            return None, "caregiver_visible must be a boolean"
        return data["caregiver_visible"], None
    if "hide_from_caregivers" in data:
        if not isinstance(data["hide_from_caregivers"], bool):
            return None, "hide_from_caregivers must be a boolean"
        return not data["hide_from_caregivers"], None
    return default, None


@reports_bp.route("", methods=["GET"], strict_slashes=False)
@auth_required
def list_reports():
    """List reports the current user is permitted to view."""
    user = current_user()
    requested = request.args.get("patient_id")
    ids = resolve_patient_scope(user, requested)
    if ids is None:
        return forbidden()

    query = {"patient_user_id": {"$in": ids}}
    role = user.get("role")
    if role == "caregiver":
        query["caregiver_visible"] = {"$ne": False}

    report_type = request.args.get("report_type")
    if report_type:
        if report_type not in REPORT_TYPE_VALUES:
            return bad_request(
                f"report_type must be one of: {', '.join(REPORT_TYPE_VALUES)}"
            )
        query["report_type"] = report_type

    docs = list(get_db().reports.find(query).sort("recorded_at", -1))

    if role == "doctor":
        logged_patients = set()
        if requested:
            pid = object_id(requested)
            if pid is not None:
                record_access_log(
                    user,
                    pid,
                    "reports_list",
                    reason="Direct doctor review of patient reports without prior permission",
                )
                logged_patients.add(pid)
        for doc in docs:
            pid = doc.get("patient_user_id")
            if pid is not None and pid not in logged_patients:
                record_access_log(
                    user,
                    pid,
                    "reports_list",
                    reason="Direct doctor review of patient reports without prior permission",
                )
                logged_patients.add(pid)

    return jsonify(
        {
            "message": "Reports retrieved",
            "reports": [serialize_report(doc) for doc in docs],
            "count": len(docs),
            "access_mode": (
                "direct_doctor_override"
                if role == "doctor"
                else ("explicit_caregiver_link" if role == "caregiver" else "self")
            ),
        }
    ), 200


@reports_bp.route("", methods=["POST"], strict_slashes=False)
@auth_required
def create_report():
    """Create a medical report for a patient."""
    user = current_user()
    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, REPORT_FIELDS)
    if error:
        return error
    error = missing_fields(data, ("title", "summary"))
    if error:
        return error

    role = user.get("role")
    if data.get("patient_id"):
        patient_id = object_id(data["patient_id"])
        if patient_id is None:
            return bad_request("patient_id is not a valid id")
    elif role == "patient":
        patient_id = user["_id"]
    else:
        return bad_request("patient_id is required")

    db = get_db()
    patient_user = db.users.find_one({"_id": patient_id, "role": "patient"})
    if not patient_user and not db.patients.find_one({"user_id": patient_id}):
        return not_found("Patient not found")

    if not can_access_patient(user, patient_id):
        return forbidden()

    report_type = data.get("report_type") or "clinical_note"
    if report_type not in REPORT_TYPE_VALUES:
        return bad_request(
            f"report_type must be one of: {', '.join(REPORT_TYPE_VALUES)}"
        )

    if data.get("recorded_at"):
        recorded_at = instant(data["recorded_at"])
        if recorded_at is None:
            return bad_request("recorded_at must be an ISO 8601 date-time")
    else:
        recorded_at = utcnow()

    timezone = _timezone(data)
    if not valid_timezone(timezone):
        return bad_request("timezone must be a valid IANA time zone")

    caregiver_visible, vis_error = _resolve_caregiver_visible(data, default=True)
    if vis_error:
        return bad_request(vis_error)

    now = utcnow()
    doc = {
        "patient_user_id": patient_id,
        "title": str(data["title"]).strip(),
        "report_type": report_type,
        "summary": str(data["summary"]).strip(),
        "recorded_at": recorded_at,
        "timezone": timezone,
        "caregiver_visible": caregiver_visible,
        "created_by": user["_id"],
        "created_at": now,
        "updated_at": now,
    }
    for key in ("findings", "clinician_name", "facility", "notes"):
        if data.get(key):
            doc[key] = str(data[key]).strip()
    if "attachments" in data:
        attachments, att_err = parse_attachments(
            data["attachments"], object_id_fn=object_id, now=now
        )
        if att_err:
            return bad_request(att_err)
        doc["attachments"] = attachments

    result = db.reports.insert_one(doc)
    if role == "doctor":
        record_access_log(
            user,
            patient_id,
            "report_create",
            resource_id=result.inserted_id,
            reason="Doctor created clinical report directly",
        )

    return jsonify(
        {
            "message": "Report created successfully",
            "report_id": oid_str(result.inserted_id),
        }
    ), 201


@reports_bp.route("/access-logs", methods=["GET"], strict_slashes=False)
@auth_required
def list_access_logs():
    """Return report/profile access audit logs for a patient or doctor."""
    user = current_user()
    role = user.get("role")
    if role == "caregiver":
        return forbidden("Caregivers cannot view clinical access audit logs")

    requested = request.args.get("patient_id")
    if role == "patient":
        if requested:
            target = object_id(requested)
            if target is None or target != user["_id"]:
                return forbidden()
        query = {"patient_user_id": user["_id"]}
    else:
        # Doctor may query a specific patient or view their own / all direct access logs
        if requested:
            target = object_id(requested)
            if target is None:
                return bad_request("patient_id is not a valid id")
            query = {"patient_user_id": target}
        else:
            query = {}

    db = get_db()
    docs = list(db.access_logs.find(query).sort("accessed_at", -1).limit(200))
    accessor_ids = list({doc["accessor_user_id"] for doc in docs if doc.get("accessor_user_id")})
    patient_ids = list({doc["patient_user_id"] for doc in docs if doc.get("patient_user_id")})
    user_ids = list(set(accessor_ids + patient_ids))
    users_by_id = (
        {u["_id"]: u for u in db.users.find({"_id": {"$in": user_ids}})}
        if user_ids
        else {}
    )

    unique_mode = request.args.get("unique", "").lower() in ("1", "true", "yes")
    if unique_mode:
        grouped = {}
        for doc in docs:
            key = (doc.get("accessor_user_id"), doc.get("patient_user_id"))
            if key not in grouped:
                grouped[key] = {"latest": doc, "count": 1, "resources": [doc.get("resource_type")]}
            else:
                grouped[key]["count"] += 1
                rtype = doc.get("resource_type")
                if rtype and rtype not in grouped[key]["resources"]:
                    grouped[key]["resources"].append(rtype)

        serialized = []
        for entry in grouped.values():
            latest = entry["latest"]
            puser = users_by_id.get(latest.get("patient_user_id"))
            item = serialize_access_log(
                latest,
                users_by_id.get(latest.get("accessor_user_id")),
                patient_name=puser.get("full_name") if puser else None,
                access_count=entry["count"],
            )
            item["resource_type"] = ", ".join(r for r in entry["resources"] if r)
            serialized.append(item)
    else:
        serialized = [
            serialize_access_log(
                doc,
                users_by_id.get(doc.get("accessor_user_id")),
                patient_name=(
                    users_by_id[doc["patient_user_id"]].get("full_name")
                    if doc.get("patient_user_id") in users_by_id
                    else None
                ),
            )
            for doc in docs
        ]

    return jsonify(
        {
            "message": "Access logs retrieved",
            "access_logs": serialized,
            "count": len(serialized),
        }
    ), 200


@reports_bp.route("/<report_id>", methods=["GET"], strict_slashes=False)
@auth_required
def get_report(report_id):
    """Return one medical report when the current user is authorized."""
    user = current_user()
    target = object_id(report_id)
    if target is None:
        return not_found("Report not found")
    doc = get_db().reports.find_one({"_id": target})
    if not doc:
        return not_found("Report not found")

    if not can_access_report(user, doc):
        if user.get("role") == "caregiver" and can_access_patient(
            user, doc["patient_user_id"]
        ):
            return forbidden("This report is restricted from caregiver view")
        return forbidden()

    if user.get("role") == "doctor":
        record_access_log(
            user,
            doc["patient_user_id"],
            "report_view",
            resource_id=doc["_id"],
            reason="Direct doctor view of medical report without prior permission",
        )

    return jsonify(
        {"message": "Report retrieved", "report": serialize_report(doc)}
    ), 200


@reports_bp.route("/<report_id>", methods=["PUT"], strict_slashes=False)
@auth_required
def update_report(report_id):
    """Update a medical report."""
    user = current_user()
    target = object_id(report_id)
    if target is None:
        return not_found("Report not found")
    db = get_db()
    doc = db.reports.find_one({"_id": target})
    if not doc:
        return not_found("Report not found")
    if not can_access_report(user, doc):
        return forbidden()

    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, REPORT_FIELDS - {"patient_id"})
    if error:
        return error

    role = user.get("role")
    if role == "caregiver" and (
        "caregiver_visible" in data or "hide_from_caregivers" in data
    ):
        return forbidden("Only the patient or a doctor can change caregiver visibility")

    updates = {}
    if "title" in data:
        if not str(data["title"]).strip():
            return bad_request("title must not be empty")
        updates["title"] = str(data["title"]).strip()
    if "summary" in data:
        if not str(data["summary"]).strip():
            return bad_request("summary must not be empty")
        updates["summary"] = str(data["summary"]).strip()
    if "report_type" in data:
        if data["report_type"] not in REPORT_TYPE_VALUES:
            return bad_request(
                f"report_type must be one of: {', '.join(REPORT_TYPE_VALUES)}"
            )
        updates["report_type"] = data["report_type"]
    if "recorded_at" in data:
        parsed = instant(data["recorded_at"])
        if parsed is None:
            return bad_request("recorded_at must be an ISO 8601 date-time")
        updates["recorded_at"] = parsed
    if "timezone" in data or "time_zone" in data:
        timezone = _timezone(data)
        if not valid_timezone(timezone):
            return bad_request("timezone must be a valid IANA time zone")
        updates["timezone"] = timezone
    if "caregiver_visible" in data or "hide_from_caregivers" in data:
        caregiver_visible, vis_error = _resolve_caregiver_visible(data)
        if vis_error:
            return bad_request(vis_error)
        updates["caregiver_visible"] = caregiver_visible

    for key in ("findings", "clinician_name", "facility", "notes"):
        if key in data:
            updates[key] = str(data[key]).strip() if data[key] is not None else ""
    now = utcnow()
    if "attachments" in data:
        attachments, att_err = parse_attachments(
            data["attachments"], object_id_fn=object_id, now=now
        )
        if att_err:
            return bad_request(att_err)
        updates["attachments"] = attachments

    updates["updated_at"] = now
    db.reports.update_one({"_id": target}, {"$set": updates})
    return jsonify(
        {"message": "Report updated successfully", "report_id": oid_str(target)}
    ), 200


@reports_bp.route("/<report_id>", methods=["DELETE"], strict_slashes=False)
@auth_required
def delete_report(report_id):
    """Delete a medical report (patient or doctor only)."""
    user = current_user()
    if user.get("role") == "caregiver":
        return forbidden("Caregivers cannot delete medical reports")
    target = object_id(report_id)
    if target is None:
        return not_found("Report not found")
    db = get_db()
    doc = db.reports.find_one({"_id": target})
    if not doc:
        return not_found("Report not found")
    if not can_access_patient(user, doc["patient_user_id"]):
        return forbidden()

    db.reports.delete_one({"_id": target})
    return jsonify(
        {"message": "Report deleted successfully", "report_id": oid_str(target)}
    ), 200

