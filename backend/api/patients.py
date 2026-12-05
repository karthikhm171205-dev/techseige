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
    generate_health_card_id,
    get_db,
    object_id,
    oid_str,
    record_access_log,
    serialize_appointment,
    serialize_care_plan,
    serialize_medication,
    serialize_patient,
    serialize_report,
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
    "village_town",
    "district",
    "phc_name",
    "preferred_language",
}

LANGUAGE_VALUES = ("en", "hi", "kn", "ta", "te", "ml", "mr", "bn", "gu")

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
    "village_town": "village_town",
    "district": "district",
    "phc_name": "phc_name",
    "preferred_language": "preferred_language",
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

    db = get_db()
    docs = list(db.patients.find({"user_id": {"$in": ids}}))
    if user.get("role") == "patient":
        patients = [serialize_patient(doc) for doc in docs]
    else:
        docs_by_uid = {doc["user_id"]: doc for doc in docs}
        users_by_uid = {
            u["_id"]: u
            for u in db.users.find({"_id": {"$in": ids}, "is_active": True})
        }
        patients = []
        for pid in ids:
            if pid in docs_by_uid:
                item = serialize_patient(docs_by_uid[pid])
                item["has_profile"] = True
                if pid in users_by_uid:
                    item["email"] = users_by_uid[pid].get("email")
                patients.append(item)
            elif pid in users_by_uid:
                puser = users_by_uid[pid]
                pid_str = oid_str(pid)
                patients.append(
                    {
                        "id": pid_str,
                        "patient_id": pid_str,
                        "user_id": pid_str,
                        "health_card_id": generate_health_card_id(pid_str),
                        "full_name": puser.get("full_name"),
                        "email": puser.get("email"),
                        "has_profile": False,
                        "preferred_language": "en",
                        "medical_history": [],
                        "allergies": [],
                        "attachments": [],
                    }
                )

    return jsonify(
        {
            "message": "Patients retrieved",
            "patients": patients,
            "count": len(patients),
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
    preferred_lang = data.get("preferred_language", "en")
    if preferred_lang not in LANGUAGE_VALUES:
        return bad_request(
            f"preferred_language must be one of: {', '.join(LANGUAGE_VALUES)}"
        )

    doc = {
        "user_id": user["_id"],
        "health_card_id": generate_health_card_id(user["_id"]),
        "full_name": str(full_name).strip(),
        "date_of_birth": data["date_of_birth"],
        "preferred_language": preferred_lang,
        "medical_history": data.get("medical_history", []),
        "allergies": data.get("allergies", []),
        "created_at": now,
        "updated_at": now,
    }
    for key in (
        "gender",
        "phone",
        "address",
        "blood_group",
        "emergency_contact",
        "village_town",
        "district",
        "phc_name",
    ):
        if key in data and data[key] is not None:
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
    q = (request.args.get("q") or "").strip().lower()
    directory = []
    for puser in patient_users:
        profile = profiles_by_uid.get(puser["_id"])
        health_card_id = (
            profile.get("health_card_id") if profile else None
        ) or generate_health_card_id(puser["_id"])
        entry = {
            "patient_id": oid_str(puser["_id"]),
            "health_card_id": health_card_id,
            "full_name": (profile.get("full_name") if profile else None)
            or puser.get("full_name"),
            "email": puser.get("email"),
            "has_profile": profile is not None,
            "date_of_birth": profile.get("date_of_birth") if profile else None,
            "blood_group": profile.get("blood_group") if profile else None,
            "village_town": profile.get("village_town") if profile else None,
            "district": profile.get("district") if profile else None,
            "phc_name": profile.get("phc_name") if profile else None,
            "preferred_language": (
                profile.get("preferred_language", "en") if profile else "en"
            ),
            "allergies": profile.get("allergies", []) if profile else [],
            "medical_history": profile.get("medical_history", []) if profile else [],
            "access_mode": "direct_doctor_override",
        }
        if q:
            haystack = " ".join(
                str(entry.get(field) or "")
                for field in (
                    "full_name",
                    "email",
                    "health_card_id",
                    "village_town",
                    "district",
                    "phc_name",
                )
            ).lower()
            if q not in haystack:
                continue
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

    if "preferred_language" in data and data["preferred_language"] not in LANGUAGE_VALUES:
        return bad_request(
            f"preferred_language must be one of: {', '.join(LANGUAGE_VALUES)}"
        )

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


@patients_bp.route("/<patient_id>/summary", methods=["GET"], strict_slashes=False)
@auth_required
def get_patient_summary(patient_id):
    """Return a consolidated continuity summary for printable rural/PHC referrals or offline caching."""
    user = current_user()
    target = object_id(patient_id)
    if target is None:
        return not_found("Patient not found")
    if not can_access_patient(user, target):
        return forbidden()

    db = get_db()
    puser = db.users.find_one({"_id": target, "role": "patient"})
    profile = db.patients.find_one({"user_id": target})
    if not puser and not profile:
        return not_found("Patient not found")

    role = user.get("role")
    if role == "doctor":
        record_access_log(
            user,
            target,
            "patient_summary",
            reason="Direct doctor review of consolidated rural/PHC referral summary",
        )

    meds = list(db.medications.find({"patient_user_id": target, "status": "active"}))
    appts = list(
        db.appointments.find({"patient_user_id": target, "status": "scheduled"}).sort(
            "scheduled_at", 1
        )
    )
    plans = list(db.care_plans.find({"patient_user_id": target, "status": "active"}))
    report_query: dict = {"patient_user_id": target}
    if role == "caregiver":
        report_query["caregiver_visible"] = {"$ne": False}
    reports = list(db.reports.find(report_query).sort("recorded_at", -1))

    patient_payload = (
        serialize_patient(profile)
        if profile
        else {
            "patient_id": oid_str(target),
            "health_card_id": generate_health_card_id(target),
            "full_name": puser.get("full_name") if puser else "",
            "allergies": [],
            "medical_history": [],
            "preferred_language": "en",
        }
    )

    return jsonify(
        {
            "message": "Patient summary retrieved",
            "generated_at": utcnow().isoformat().replace("+00:00", "Z"),
            "patient": patient_payload,
            "medications": [serialize_medication(m) for m in meds],
            "appointments": [serialize_appointment(a) for a in appts],
            "care_plans": [serialize_care_plan(p) for p in plans],
            "reports": [serialize_report(r) for r in reports],
        }
    ), 200
