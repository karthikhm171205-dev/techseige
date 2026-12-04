"""Patients Blueprint for CareBridge."""

from flask import Blueprint, jsonify, request

from api.common import (
    bad_request,
    body,
    conflict,
    forbidden,
    not_found,
    parse_attachments,
    unknown_fields,
    valid_date,
)
from repo import (
    accessible_patient_ids,
    can_access_patient,
    get_db,
    object_id,
    oid_str,
    record_access_log,
    serialize_patient,
    utcnow,
)
from security import auth_required, current_user

patients_bp = Blueprint("patients", __name__)

PATIENT_FIELDS = {
    "full_name",
    "name",
    "date_of_birth",
    "gender",
    "phone",
    "address",
    "blood_group",
    "emergency_contact",
    "medical_history",
    "allergies",
    "attachments",
}

FIELD_MAP = {
    "full_name": "full_name",
    "name": "full_name",
    "date_of_birth": "date_of_birth",
    "gender": "gender",
    "phone": "phone",
    "address": "address",
    "blood_group": "blood_group",
    "emergency_contact": "emergency_contact",
    "medical_history": "medical_history",
    "allergies": "allergies",
}


@patients_bp.route("", methods=["GET"], strict_slashes=False)
@auth_required
def list_patients():
    """List the patient profiles the current user may access."""
    user = current_user()
    requested = request.args.get("patient_id")
    if requested:
        patient_id = object_id(requested)
        if patient_id is None or not can_access_patient(user, patient_id):
            return forbidden()
        ids = [patient_id]
    else:
        ids = accessible_patient_ids(user)

    docs = list(get_db().patients.find({"user_id": {"$in": ids}}))
    return jsonify(
        {
            "message": "Patients retrieved",
            "patients": [serialize_patient(doc) for doc in docs],
            "count": len(docs),
        }
    ), 200


@patients_bp.route("", methods=["POST"], strict_slashes=False)
@auth_required
def create_patient():
    """Create the signed-in patient's own profile."""
    user = current_user()
    if user.get("role") != "patient":
        return forbidden("Only a patient can create their own profile")

    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, PATIENT_FIELDS)
    if error:
        return error

    full_name = data.get("full_name") or data.get("name")
    if not full_name:
        return bad_request("full_name is required")
    if not data.get("date_of_birth"):
        return bad_request("date_of_birth is required (YYYY-MM-DD)")
    if not valid_date(data["date_of_birth"]):
        return bad_request("date_of_birth must be YYYY-MM-DD")

    db = get_db()
    if db.patients.find_one({"user_id": user["_id"]}):
        return conflict("A patient profile already exists for this account")

    now = utcnow()
    doc = {
        "user_id": user["_id"],
        "full_name": str(full_name).strip(),
        "date_of_birth": data["date_of_birth"],
        "medical_history": data.get("medical_history", []),
        "allergies": data.get("allergies", []),
        "created_at": now,
        "updated_at": now,
    }
    for key in ("gender", "phone", "address", "blood_group", "emergency_contact"):
        if key in data:
            doc[key] = data[key]
    if "attachments" in data:
        attachments, att_err = parse_attachments(
            data["attachments"], object_id_fn=object_id, now=now
        )
        if att_err:
            return bad_request(att_err)
        doc["attachments"] = attachments

    result = db.patients.insert_one(doc)
    return jsonify(
        {
            "message": "Patient created successfully",
            "patient_id": oid_str(user["_id"]),
            "profile_id": oid_str(result.inserted_id),
        }
    ), 201


@patients_bp.route("/directory", methods=["GET"], strict_slashes=False)
@auth_required
def patient_directory():
    """Return all registered patients for direct doctor lookup without prior permission."""
    user = current_user()
    if user.get("role") != "doctor":
        return forbidden("Only doctors can access the full patient directory directly")

    db = get_db()
    patient_users = list(db.users.find({"role": "patient", "is_active": True}))
    profiles_by_uid = {
        doc["user_id"]: doc
        for doc in db.patients.find({"user_id": {"$in": [u["_id"] for u in patient_users]}})
    }
    directory = []
    for puser in patient_users:
        profile = profiles_by_uid.get(puser["_id"])
        entry = {
            "patient_id": oid_str(puser["_id"]),
            "full_name": (profile.get("full_name") if profile else None)
            or puser.get("full_name"),
            "email": puser.get("email"),
            "has_profile": profile is not None,
            "date_of_birth": profile.get("date_of_birth") if profile else None,
            "blood_group": profile.get("blood_group") if profile else None,
            "allergies": profile.get("allergies", []) if profile else [],
            "medical_history": profile.get("medical_history", []) if profile else [],
            "access_mode": "direct_doctor_override",
        }
        directory.append(entry)

    return jsonify(
        {
            "message": "Patient directory retrieved",
            "patients": directory,
            "count": len(directory),
        }
    ), 200


@patients_bp.route("/<patient_id>", methods=["GET"], strict_slashes=False)
@auth_required
def get_patient(patient_id):
    """Return one patient profile when the current user is authorized."""
    user = current_user()
    target = object_id(patient_id)
    if target is None:
        return not_found("Patient not found")
    if not can_access_patient(user, target):
        return forbidden()
    doc = get_db().patients.find_one({"user_id": target})
    if not doc:
        return not_found("Patient not found")
    if user.get("role") == "doctor":
        record_access_log(
            user,
            target,
            "patient_profile",
            resource_id=doc.get("_id"),
            reason="Direct doctor access to patient profile without prior permission",
        )
    return jsonify(
        {"message": "Patient retrieved", "patient": serialize_patient(doc)}
    ), 200


@patients_bp.route("/<patient_id>", methods=["PUT"], strict_slashes=False)
@auth_required
def update_patient(patient_id):
    """Update a patient profile the current user is authorized to access."""
    user = current_user()
    target = object_id(patient_id)
    if target is None:
        return not_found("Patient not found")
    if not can_access_patient(user, target):
        return forbidden()

    db = get_db()
    if not db.patients.find_one({"user_id": target}):
        return not_found("Patient not found")

    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, PATIENT_FIELDS)
    if error:
        return error
    if "date_of_birth" in data and not valid_date(data["date_of_birth"]):
        return bad_request("date_of_birth must be YYYY-MM-DD")
    if ("full_name" in data or "name" in data) and not (
        data.get("full_name") or data.get("name")
    ):
        return bad_request("full_name must not be empty")

    updates = {
        FIELD_MAP[key]: value
        for key, value in data.items()
        if key in FIELD_MAP and key != "name"
    }
    if "name" in data and "full_name" not in data:
        updates["full_name"] = data["name"]
    now = utcnow()
    if "attachments" in data:
        attachments, att_err = parse_attachments(
            data["attachments"], object_id_fn=object_id, now=now
        )
        if att_err:
            return bad_request(att_err)
        updates["attachments"] = attachments
    updates["updated_at"] = now

    db.patients.update_one({"user_id": target}, {"$set": updates})
    return jsonify(
        {
            "message": "Patient updated successfully",
            "patient_id": oid_str(target),
        }
    ), 200
