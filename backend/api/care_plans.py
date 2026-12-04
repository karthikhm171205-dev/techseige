"""Care-Plans Blueprint for CareBridge."""

from flask import Blueprint, jsonify, request

from api.common import (
    bad_request,
    body,
    conflict,
    forbidden,
    instant,
    missing_fields,
    not_found,
    parse_attachments,
    unknown_fields,
    valid_timezone,
)
from care_workflow.follow_ups import (
    can_transition_care_plan,
    can_transition_follow_up,
)
from repo import (
    can_access_patient,
    get_db,
    object_id,
    oid_str,
    resolve_patient_scope,
    serialize_care_plan,
    serialize_follow_up,
    utcnow,
)
from security import auth_required, current_user

care_plans_bp = Blueprint("care_plans", __name__)

PLAN_FIELDS = {"patient_id", "title", "description", "status", "follow_up_tasks", "attachments"}
TASK_FIELDS = {
    "id",
    "title",
    "description",
    "due_at",
    "due_date",
    "timezone",
    "notes",
    "status",
}
PLAN_STATUS_VALUES = ("active", "completed", "archived")
FOLLOW_UP_STATUS_VALUES = ("pending", "completed", "cancelled")


def _follow_up_doc(task, patient_id, plan_id, user_id, now):
    """Validate one follow-up task; return ``(doc, error_message)``."""
    extra = sorted(set(task) - TASK_FIELDS)
    if extra:
        return None, f"Invalid follow-up fields: {', '.join(extra)}"
    title = task.get("title") or task.get("description")
    if not title:
        return None, "follow-up title is required"
    due_at = instant(task.get("due_at") or task.get("due_date"))
    if due_at is None:
        return None, "follow-up due_at must be an ISO 8601 date-time"
    timezone = task.get("timezone") or "UTC"
    if not valid_timezone(timezone):
        return None, "follow-up timezone must be a valid IANA time zone"
    status = task.get("status") or "pending"
    if status not in FOLLOW_UP_STATUS_VALUES:
        return None, "follow-up status must be pending, completed or cancelled"

    doc = {
        "patient_user_id": patient_id,
        "care_plan_id": plan_id,
        "title": str(title).strip(),
        "due_at": due_at,
        "timezone": timezone,
        "status": status,
        "created_by": user_id,
        "created_at": now,
        "updated_at": now,
    }
    if task.get("notes"):
        doc["notes"] = task["notes"]
    if status == "completed":
        doc["completed_at"] = now
    return doc, None


@care_plans_bp.route("", methods=["GET"], strict_slashes=False)
@auth_required
def list_care_plans():
    """List care plans for patients the current user may access."""
    user = current_user()
    ids = resolve_patient_scope(user, request.args.get("patient_id"))
    if ids is None:
        return forbidden()
    docs = list(get_db().care_plans.find({"patient_user_id": {"$in": ids}}))
    return jsonify(
        {
            "message": "Care plans retrieved",
            "care_plans": [serialize_care_plan(doc) for doc in docs],
            "count": len(docs),
        }
    ), 200


@care_plans_bp.route("", methods=["POST"], strict_slashes=False)
@auth_required
def create_care_plan():
    """Create a care plan and its follow-up tasks."""
    user = current_user()
    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, PLAN_FIELDS)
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

    status = data.get("status") or "active"
    if status not in PLAN_STATUS_VALUES:
        return bad_request(f"status must be one of: {', '.join(PLAN_STATUS_VALUES)}")

    tasks = data.get("follow_up_tasks", [])
    if not isinstance(tasks, list):
        return bad_request("follow_up_tasks must be a list")

    now = utcnow()
    db = get_db()
    plan_doc = {
        "patient_user_id": patient_id,
        "title": str(data["title"]).strip(),
        "status": status,
        "created_by": user["_id"],
        "created_at": now,
        "updated_at": now,
    }
    if data.get("description"):
        plan_doc["description"] = data["description"]
    if "attachments" in data:
        attachments, att_err = parse_attachments(
            data["attachments"], object_id_fn=object_id, now=now
        )
        if att_err:
            return bad_request(att_err)
        plan_doc["attachments"] = attachments

    plan_id = db.care_plans.insert_one(plan_doc).inserted_id
    follow_up_ids = []
    for task in tasks:
        if not isinstance(task, dict):
            return bad_request("each follow_up_task must be an object")
        task_doc, message = _follow_up_doc(task, patient_id, plan_id, user["_id"], now)
        if message:
            return bad_request(message)
        follow_up_ids.append(oid_str(db.follow_ups.insert_one(task_doc).inserted_id))

    return jsonify(
        {
            "message": "Care plan created successfully",
            "care_plan_id": oid_str(plan_id),
            "follow_up_ids": follow_up_ids,
        }
    ), 201


@care_plans_bp.route("/<care_plan_id>", methods=["GET"], strict_slashes=False)
@auth_required
def get_care_plan(care_plan_id):
    """Return a care plan and its follow-up tasks."""
    user = current_user()
    target = object_id(care_plan_id)
    if target is None:
        return not_found("Care plan not found")
    db = get_db()
    plan = db.care_plans.find_one({"_id": target})
    if not plan:
        return not_found("Care plan not found")
    if not can_access_patient(user, plan["patient_user_id"]):
        return forbidden()

    follow_ups = list(db.follow_ups.find({"care_plan_id": target}))
    return jsonify(
        {
            "message": "Care plan retrieved",
            "care_plan": serialize_care_plan(plan),
            "follow_ups": [serialize_follow_up(doc) for doc in follow_ups],
        }
    ), 200


@care_plans_bp.route("/<care_plan_id>", methods=["PUT"], strict_slashes=False)
@auth_required
def update_care_plan(care_plan_id):
    """Update a care plan and apply follow-up status transitions."""
    user = current_user()
    target = object_id(care_plan_id)
    if target is None:
        return not_found("Care plan not found")
    db = get_db()
    plan = db.care_plans.find_one({"_id": target})
    if not plan:
        return not_found("Care plan not found")
    if not can_access_patient(user, plan["patient_user_id"]):
        return forbidden()

    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, PLAN_FIELDS - {"patient_id"})
    if error:
        return error

    now = utcnow()
    plan_updates = {}
    if "title" in data:
        if not str(data["title"]).strip():
            return bad_request("title must not be empty")
        plan_updates["title"] = str(data["title"]).strip()
    if "description" in data:
        plan_updates["description"] = data["description"]
    if "attachments" in data:
        attachments, att_err = parse_attachments(
            data["attachments"], object_id_fn=object_id, now=now
        )
        if att_err:
            return bad_request(att_err)
        plan_updates["attachments"] = attachments

    tasks = data.get("follow_up_tasks")
    if tasks is not None and not isinstance(tasks, list):
        return bad_request("follow_up_tasks must be a list")

    if "status" in data:
        status = data["status"]
        if status not in PLAN_STATUS_VALUES:
            return bad_request(
                f"status must be one of: {', '.join(PLAN_STATUS_VALUES)}"
            )
        current_follow_ups = list(db.follow_ups.find({"care_plan_id": target}))
        if not can_transition_care_plan(
            plan.get("status", "active"), status, current_follow_ups
        ):
            return conflict(f"Care plan cannot move to {status} yet")
        plan_updates["status"] = status

    for task in tasks or []:
        if not isinstance(task, dict):
            return bad_request("each follow_up_task must be an object")
        task_id = object_id(task.get("id"))
        if task_id is None:
            return bad_request("each follow-up update needs an id")
        follow_up = db.follow_ups.find_one(
            {"_id": task_id, "care_plan_id": target}
        )
        if not follow_up:
            return not_found("Follow-up not found")

        updates = {}
        if "status" in task:
            status = task["status"]
            if status not in FOLLOW_UP_STATUS_VALUES:
                return bad_request(
                    "follow-up status must be pending, completed or cancelled"
                )
            if status != follow_up.get("status") and not can_transition_follow_up(
                follow_up.get("status", "pending"), status
            ):
                return conflict(
                    f"Follow-up cannot move from "
                    f"{follow_up.get('status', 'pending')} to {status}"
                )
            updates["status"] = status
            if status == "completed":
                updates["completed_at"] = now
            elif "completed_at" in follow_up:
                db.follow_ups.update_one(
                    {"_id": task_id}, {"$unset": {"completed_at": ""}}
                )
        if "title" in task:
            if not str(task["title"]).strip():
                return bad_request("follow-up title must not be empty")
            updates["title"] = str(task["title"]).strip()
        if "notes" in task:
            updates["notes"] = task["notes"]
        due_at = task.get("due_at") or task.get("due_date")
        if due_at is not None:
            parsed = instant(due_at)
            if parsed is None:
                return bad_request("follow-up due_at must be an ISO 8601 date-time")
            updates["due_at"] = parsed
        if "timezone" in task:
            if not valid_timezone(task["timezone"]):
                return bad_request(
                    "follow-up timezone must be a valid IANA time zone"
                )
            updates["timezone"] = task["timezone"]

        updates["updated_at"] = now
        db.follow_ups.update_one({"_id": task_id}, {"$set": updates})

    plan_updates["updated_at"] = now
    db.care_plans.update_one({"_id": target}, {"$set": plan_updates})
    return jsonify(
        {"message": "Care plan updated successfully", "care_plan_id": oid_str(target)}
    ), 200
