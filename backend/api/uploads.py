"""File and photo upload blueprint for CareBridge.

Supports uploading photos/documents of medical reports, medication bottles,
prescriptions, appointments, care plans, and patient records with strict
server-side patient authorization on both upload and download.
"""

import io
import os
from pathlib import Path
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request, send_file
from werkzeug.utils import secure_filename

from api.common import bad_request, forbidden, not_found
from database.blob_store import get_private_file, is_blob_enabled, put_private_file
from repo import (
    can_access_patient,
    get_db,
    object_id,
    serialize_upload,
    utcnow,
)
from security import auth_required, current_user

uploads_bp = Blueprint("uploads", __name__)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif", "pdf"}
ALLOWED_CATEGORIES = (
    "report",
    "medication",
    "profile",
    "appointment",
    "care_plan",
    "other",
)
MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB

CONTENT_TYPE_FALLBACK = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "gif": "image/gif",
    "pdf": "application/pdf",
}


def _upload_root() -> Path:
    configured = current_app.config.get("UPLOAD_FOLDER")
    if configured:
        root = Path(configured)
    elif os.getenv("VERCEL"):
        root = Path("/tmp/carebridge_uploads")
    else:
        root = Path(__file__).resolve().parents[1] / "uploads"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _extension(filename: str) -> str:
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].lower()


@uploads_bp.route("", methods=["POST"], strict_slashes=False)
@auth_required
def upload_file():
    """Upload a photo or document for an authorized patient."""
    user = current_user()
    if "file" not in request.files:
        return bad_request("A file field is required in multipart/form-data")

    file = request.files["file"]
    if not file or not file.filename:
        return bad_request("Selected file has no filename")

    clean_name = secure_filename(file.filename) or "attachment"
    ext = _extension(clean_name)
    if ext not in ALLOWED_EXTENSIONS:
        return bad_request(
            f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    patient_raw = request.form.get("patient_id") or request.args.get("patient_id")
    if patient_raw:
        patient_id = object_id(patient_raw)
        if patient_id is None:
            return bad_request("patient_id is not a valid id")
    elif user.get("role") == "patient":
        patient_id = user["_id"]
    else:
        return bad_request("patient_id is required")

    if not can_access_patient(user, patient_id):
        return forbidden()

    category = request.form.get("category") or "other"
    if category not in ALLOWED_CATEGORIES:
        return bad_request(
            f"category must be one of: {', '.join(ALLOWED_CATEGORIES)}"
        )

    raw_bytes = file.read(MAX_FILE_BYTES + 1)
    size_bytes = len(raw_bytes)
    if size_bytes == 0:
        return bad_request("Uploaded file is empty")
    if size_bytes > MAX_FILE_BYTES:
        return bad_request("Uploaded file exceeds the 5 MB limit")

    stored_name = f"{uuid4().hex}.{ext}"
    content_type = file.mimetype or CONTENT_TYPE_FALLBACK.get(
        ext, "application/octet-stream"
    )
    use_blob = not current_app.config.get("UPLOAD_FOLDER") and is_blob_enabled()
    if use_blob:
        put_private_file(
            f"carebridge/uploads/{stored_name}",
            raw_bytes,
            content_type[:120],
        )
    else:
        dest = _upload_root() / stored_name
        dest.write_bytes(raw_bytes)

    now = utcnow()
    doc = {
        "patient_user_id": patient_id,
        "uploaded_by": user["_id"],
        "category": category,
        "filename": clean_name[:255],
        "stored_name": stored_name,
        "storage": "vercel_blob" if use_blob else "local",
        "content_type": content_type[:120],
        "size_bytes": size_bytes,
        "created_at": now,
    }
    result = get_db().uploads.insert_one(doc)
    doc["_id"] = result.inserted_id

    return jsonify(
        {
            "message": "File uploaded successfully",
            "attachment": serialize_upload(doc),
        }
    ), 201


@uploads_bp.route("/<upload_id>", methods=["GET"], strict_slashes=False)
@auth_required
def download_file(upload_id):
    """Serve an uploaded photo/document if the caller is authorized."""
    user = current_user()
    target = object_id(upload_id)
    if target is None:
        return not_found("File not found")

    db = get_db()
    doc = db.uploads.find_one({"_id": target})
    if not doc:
        return not_found("File not found")

    if not can_access_patient(user, doc["patient_user_id"]):
        return forbidden()

    # Caregivers cannot download files attached only to restricted reports
    if user.get("role") == "caregiver":
        linked_reports = list(db.reports.find({"attachments.file_id": target}))
        if linked_reports and all(
            not bool(rep.get("caregiver_visible", True)) for rep in linked_reports
        ):
            return forbidden("This attachment belongs to a restricted report")

    if doc.get("storage") == "vercel_blob" and is_blob_enabled():
        raw_bytes = get_private_file(f"carebridge/uploads/{doc['stored_name']}")
        if raw_bytes is None:
            return not_found("Stored file is missing")
        return send_file(
            io.BytesIO(raw_bytes),
            mimetype=doc.get("content_type", "application/octet-stream"),
            download_name=doc.get("filename", "attachment"),
        )

    path = _upload_root() / doc["stored_name"]
    if not path.is_file():
        return not_found("Stored file is missing")

    return send_file(
        path,
        mimetype=doc.get("content_type", "application/octet-stream"),
        download_name=doc.get("filename", "attachment"),
    )

