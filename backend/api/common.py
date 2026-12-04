"""Shared request, response and field-validation helpers."""

import re

from flask import jsonify, request

from care_workflow.timeutil import get_zone, parse_date, parse_datetime

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CLOCK_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def body():
    """Return the JSON object body, or ``None`` when it is absent/invalid."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def error(code, message, status):
    return jsonify({"error": code, "message": message}), status


def bad_request(message):
    return error("bad_request", message, 400)


def unauthorized(message="Authentication required"):
    return error("unauthorized", message, 401)


def forbidden(message="You do not have access to this resource"):
    return error("forbidden", message, 403)


def not_found(message="Resource not found"):
    return error("not_found", message, 404)


def conflict(message):
    return error("conflict", message, 409)


def unknown_fields(data, allowed):
    """Return a 400 response when ``data`` has fields outside ``allowed``."""
    extra = sorted(set(data) - set(allowed))
    if extra:
        return bad_request(f"Invalid fields: {', '.join(extra)}")
    return None


def missing_fields(data, required):
    """Return a 400 response when a required field is missing or empty."""
    missing = [field for field in required if data.get(field) in (None, "")]
    if missing:
        return bad_request(f"Missing required fields: {', '.join(missing)}")
    return None


def valid_date(value):
    if not isinstance(value, str) or not DATE_RE.match(value):
        return False
    try:
        parse_date(value)
    except ValueError:
        return False
    return True


def valid_clock(value):
    return isinstance(value, str) and bool(CLOCK_RE.match(value))


def valid_timezone(value):
    try:
        get_zone(value)
    except ValueError:
        return False
    return True


def instant(value):
    """Parse an ISO instant to aware UTC, returning ``None`` when invalid."""
    try:
        return parse_datetime(value)
    except (TypeError, ValueError):
        return None


def parse_attachments(raw, *, object_id_fn, now):
    """Validate and normalize attachment metadata references for MongoDB storage."""
    if raw is None:
        return [], None
    if not isinstance(raw, list):
        return None, "attachments must be a list"
    normalized = []
    for item in raw:
        if not isinstance(item, dict):
            return None, "each attachment must be an object"
        file_id = object_id_fn(item.get("file_id") or item.get("id"))
        filename = item.get("filename")
        content_type = item.get("content_type")
        url = item.get("url")
        if file_id is None or not filename or not content_type or not url:
            return None, "each attachment requires file_id, filename, content_type, and url"
        uploaded_at = now
        if item.get("uploaded_at"):
            parsed = instant(item["uploaded_at"])
            if parsed is None:
                return None, "attachment uploaded_at must be an ISO 8601 date-time"
            uploaded_at = parsed
        size_bytes = item.get("size_bytes", 0)
        if not isinstance(size_bytes, int) or size_bytes < 0:
            return None, "attachment size_bytes must be a non-negative integer"
        normalized.append(
            {
                "file_id": file_id,
                "filename": str(filename).strip()[:255],
                "content_type": str(content_type).strip()[:120],
                "url": str(url).strip()[:500],
                "size_bytes": size_bytes,
                "uploaded_at": uploaded_at,
            }
        )
    return normalized, None
