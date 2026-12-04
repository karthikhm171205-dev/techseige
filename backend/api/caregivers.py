"""Caregivers Blueprint for CareBridge."""

from flask import Blueprint, jsonify, request

from api.common import (
    bad_request,
    body,
    forbidden,
    not_found,
    unknown_fields,
)
from repo import can_access_patient, get_db, object_id, oid_str, utcnow
from security import auth_required, current_user

caregivers_bp = Blueprint("caregivers", __name__)

ASSIGN_FIELDS = {"caregiver_id", "caregiver_email", "authorization_type", "patient_id"}
REVOKE_FIELDS = {"caregiver_id", "caregiver_email", "patient_id"}


def _resolve_caregiver_user(db, data):
    """Look up a caregiver user by ``caregiver_id`` or ``caregiver_email``."""
    caregiver_id_raw = data.get("caregiver_id")
    caregiver_email_raw = data.get("caregiver_email")

    if caregiver_id_raw is not None and caregiver_id_raw != "":
        caregiver_id = object_id(caregiver_id_raw)
        if caregiver_id is None:
            return None, bad_request("caregiver_id is not a valid id")
        caregiver = db.users.find_one({"_id": caregiver_id})
        if not caregiver:
            return None, not_found("Caregiver user not found")
        return caregiver, None

    if caregiver_email_raw is not None and str(caregiver_email_raw).strip():
        email = str(caregiver_email_raw).strip().lower()
        caregiver = db.users.find_one({"email": email})
        if not caregiver:
            return None, not_found("Caregiver user not found")
        return caregiver, None

    return None, bad_request("caregiver_id or caregiver_email is required")


@caregivers_bp.route("", methods=["GET"], strict_slashes=False)
@auth_required
def list_caregivers():
    """List active caregivers for a patient the current user may access."""
    user = current_user()
    requested = request.args.get("patient_id")
    if requested:
        patient_id = object_id(requested)
    elif user.get("role") == "patient":
        patient_id = user["_id"]
    else:
        patient_id = None
    if patient_id is None:
        return bad_request("patient_id is required")
    if not can_access_patient(user, patient_id):
        return forbidden()

    db = get_db()
    links = list(
        db.caregiver_links.find({"patient_user_id": patient_id, "status": "active"})
    )
    caregivers = []
    for link in links:
        caregiver = db.users.find_one({"_id": link["caregiver_user_id"]})
        if caregiver:
            caregivers.append(
                {
                    "link_id": oid_str(link["_id"]),
                    "caregiver_id": oid_str(caregiver["_id"]),
                    "full_name": caregiver.get("full_name"),
                    "email": caregiver.get("email"),
                    "granted_at": (
                        link["granted_at"].isoformat().replace("+00:00", "Z")
                        if link.get("granted_at")
                        else None
                    ),
                }
            )
    return jsonify(
        {
            "message": "Caregivers retrieved",
            "caregivers": caregivers,
            "count": len(caregivers),
        }
    ), 200


@caregivers_bp.route("", methods=["POST"], strict_slashes=False)
@auth_required
def assign_caregiver():
    """Authorize a caregiver for the signed-in patient."""
    user = current_user()
    if user.get("role") != "patient":
        return forbidden("Only a patient can authorize a caregiver")

    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, ASSIGN_FIELDS)
    if error:
        return error

    db = get_db()
    caregiver, err_resp = _resolve_caregiver_user(db, data)
    if err_resp is not None:
        return err_resp
    if caregiver.get("role") != "caregiver":
        return bad_request("Target user does not have the caregiver role")
    if not caregiver.get("is_active", True):
        return bad_request("Caregiver account is inactive")

    caregiver_id = caregiver["_id"]
    now = utcnow()
    existing = db.caregiver_links.find_one(
        {"patient_user_id": user["_id"], "caregiver_user_id": caregiver_id}
    )
    if existing:
        db.caregiver_links.update_one(
            {"_id": existing["_id"]},
            {
                "$set": {
                    "status": "active",
                    "granted_by": user["_id"],
                    "granted_at": now,
                    "updated_at": now,
                },
                "$unset": {"revoked_by": "", "revoked_at": ""},
            },
        )
        link_id = existing["_id"]
    else:
        link_id = db.caregiver_links.insert_one(
            {
                "patient_user_id": user["_id"],
                "caregiver_user_id": caregiver_id,
                "status": "active",
                "granted_by": user["_id"],
                "granted_at": now,
                "updated_at": now,
            }
        ).inserted_id

    return jsonify(
        {
            "message": "Caregiver assigned successfully",
            "link_id": oid_str(link_id),
            "patient_id": oid_str(user["_id"]),
            "caregiver_id": oid_str(caregiver_id),
        }
    ), 201


@caregivers_bp.route("/revoke", methods=["POST"], strict_slashes=False)
@auth_required
def revoke_caregiver():
    """Revoke a caregiver's access for the signed-in patient."""
    user = current_user()
    if user.get("role") != "patient":
        return forbidden("Only a patient can revoke a caregiver")

    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = unknown_fields(data, REVOKE_FIELDS)
    if error:
        return error

    db = get_db()
    caregiver, err_resp = _resolve_caregiver_user(db, data)
    if err_resp is not None:
        return err_resp

    caregiver_id = caregiver["_id"]
    link = db.caregiver_links.find_one(
        {
            "patient_user_id": user["_id"],
            "caregiver_user_id": caregiver_id,
            "status": "active",
        }
    )
    if not link:
        return not_found("Active caregiver link not found")

    now = utcnow()
    db.caregiver_links.update_one(
        {"_id": link["_id"]},
        {
            "$set": {
                "status": "revoked",
                "revoked_by": user["_id"],
                "revoked_at": now,
                "updated_at": now,
            }
        },
    )
    return jsonify(
        {
            "message": "Caregiver access revoked successfully",
            "patient_id": oid_str(user["_id"]),
            "caregiver_id": oid_str(caregiver_id),
        }
    ), 200
