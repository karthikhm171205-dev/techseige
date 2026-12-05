"""MongoDB JSON Schema validators for CareBridge collections.

All timestamps are stored as BSON dates in UTC. Calendar-only values
(for example date of birth) are stored as ``YYYY-MM-DD`` strings so that a
time-zone conversion can never shift the calendar day. IANA time-zone names
are stored alongside every user-facing scheduled date/time.
"""

from database.collections import (
    ACCESS_LOGS,
    APPOINTMENTS,
    CAREGIVER_LINKS,
    CARE_PLANS,
    FOLLOW_UPS,
    MEDICATIONS,
    NOTIFICATIONS,
    PATIENTS,
    REPORTS,
    UPLOADS,
    USERS,
)

ROLE_VALUES = ("patient", "caregiver", "doctor")
CAREGIVER_LINK_STATUS_VALUES = ("active", "revoked")
MEDICATION_STATUS_VALUES = ("active", "stopped")
APPOINTMENT_STATUS_VALUES = ("scheduled", "completed", "cancelled")
CARE_PLAN_STATUS_VALUES = ("active", "completed", "archived")
FOLLOW_UP_STATUS_VALUES = ("pending", "completed", "cancelled")
NOTIFICATION_STATUS_VALUES = ("pending", "read", "dismissed")
NOTIFICATION_TYPE_VALUES = ("medication", "appointment", "care_plan", "follow_up")
REPORT_TYPE_VALUES = (
    "lab",
    "imaging",
    "clinical_note",
    "discharge_summary",
    "vitals",
    "other",
)
ACCESS_MODE_VALUES = ("self", "explicit_caregiver_link", "direct_doctor_override")
GENDER_VALUES = ("female", "male", "other", "prefer_not_to_say")
BLOOD_GROUP_VALUES = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "unknown")
LANGUAGE_VALUES = ("en", "hi", "kn", "ta", "te", "ml", "mr", "bn", "gu")

OBJECT_ID = {"bsonType": "objectId"}
UTC_DATE = {"bsonType": "date"}
NON_EMPTY_STRING = {"bsonType": "string", "minLength": 1}
DATE_ONLY_STRING = {
    "bsonType": "string",
    "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$",
}
CLOCK_TIME_STRING = {
    "bsonType": "string",
    "pattern": "^([01][0-9]|2[0-3]):[0-5][0-9]$",
}
EMAIL_STRING = {
    "bsonType": "string",
    "pattern": "^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$",
}
TIME_ZONE_STRING = {
    "bsonType": "string",
    "minLength": 1,
    "maxLength": 64,
}
ATTACHMENT_OBJECT = {
    "bsonType": "object",
    "required": ["file_id", "filename", "content_type", "url"],
    "additionalProperties": False,
    "properties": {
        "file_id": OBJECT_ID,
        "filename": {"bsonType": "string", "minLength": 1, "maxLength": 255},
        "content_type": {"bsonType": "string", "minLength": 1, "maxLength": 120},
        "url": {"bsonType": "string", "minLength": 1, "maxLength": 500},
        "size_bytes": {"bsonType": "int", "minimum": 0},
        "uploaded_at": UTC_DATE,
    },
}
ATTACHMENT_ARRAY = {"bsonType": "array", "items": ATTACHMENT_OBJECT}
UPLOAD_CATEGORY_VALUES = (
    "report",
    "medication",
    "profile",
    "appointment",
    "care_plan",
    "other",
)


def _schema(required, properties):
    return {
        "$jsonSchema": {
            "bsonType": "object",
            "required": required,
            "additionalProperties": False,
            "properties": properties,
        }
    }


USERS_SCHEMA = _schema(
    [
        "email",
        "password_hash",
        "full_name",
        "role",
        "is_active",
        "created_at",
        "updated_at",
    ],
    {
        "_id": OBJECT_ID,
        "email": EMAIL_STRING,
        "password_hash": {"bsonType": "string", "minLength": 20},
        "full_name": {"bsonType": "string", "minLength": 1, "maxLength": 120},
        "role": {"enum": list(ROLE_VALUES)},
        "is_active": {"bsonType": "bool"},
        "created_at": UTC_DATE,
        "updated_at": UTC_DATE,
    },
)

PATIENTS_SCHEMA = _schema(
    [
        "user_id",
        "full_name",
        "date_of_birth",
        "medical_history",
        "allergies",
        "created_at",
        "updated_at",
    ],
    {
        "_id": OBJECT_ID,
        "user_id": OBJECT_ID,
        "full_name": {"bsonType": "string", "minLength": 1, "maxLength": 120},
        "date_of_birth": DATE_ONLY_STRING,
        "gender": {"enum": list(GENDER_VALUES)},
        "phone": {"bsonType": "string", "maxLength": 32},
        "health_card_id": {"bsonType": "string", "minLength": 4, "maxLength": 32},
        "village_town": {"bsonType": "string", "maxLength": 120},
        "district": {"bsonType": "string", "maxLength": 120},
        "phc_name": {"bsonType": "string", "maxLength": 200},
        "preferred_language": {"enum": list(LANGUAGE_VALUES)},
        "address": {
            "bsonType": "object",
            "additionalProperties": False,
            "properties": {
                "line1": {"bsonType": "string", "maxLength": 200},
                "line2": {"bsonType": "string", "maxLength": 200},
                "city": {"bsonType": "string", "maxLength": 120},
                "state": {"bsonType": "string", "maxLength": 120},
                "postal_code": {"bsonType": "string", "maxLength": 32},
                "country": {"bsonType": "string", "maxLength": 120},
            },
        },
        "blood_group": {"enum": list(BLOOD_GROUP_VALUES)},
        "emergency_contact": {
            "bsonType": "object",
            "additionalProperties": False,
            "properties": {
                "name": {"bsonType": "string", "maxLength": 120},
                "relationship": {"bsonType": "string", "maxLength": 80},
                "phone": {"bsonType": "string", "maxLength": 32},
            },
        },
        "medical_history": {
            "bsonType": "array",
            "items": {
                "bsonType": "object",
                "required": ["condition"],
                "additionalProperties": False,
                "properties": {
                    "condition": {"bsonType": "string", "minLength": 1, "maxLength": 200},
                    "diagnosed_on": DATE_ONLY_STRING,
                    "notes": {"bsonType": "string", "maxLength": 2000},
                },
            },
        },
        "allergies": {
            "bsonType": "array",
            "items": {"bsonType": "string", "minLength": 1, "maxLength": 120},
        },
        "attachments": ATTACHMENT_ARRAY,
        "created_at": UTC_DATE,
        "updated_at": UTC_DATE,
    },
)

CAREGIVER_LINKS_SCHEMA = _schema(
    [
        "patient_user_id",
        "caregiver_user_id",
        "status",
        "granted_by",
        "granted_at",
        "updated_at",
    ],
    {
        "_id": OBJECT_ID,
        "patient_user_id": OBJECT_ID,
        "caregiver_user_id": OBJECT_ID,
        "status": {"enum": list(CAREGIVER_LINK_STATUS_VALUES)},
        "granted_by": OBJECT_ID,
        "granted_at": UTC_DATE,
        "revoked_by": OBJECT_ID,
        "revoked_at": UTC_DATE,
        "updated_at": UTC_DATE,
    },
)

MEDICATIONS_SCHEMA = _schema(
    [
        "patient_user_id",
        "name",
        "dosage_text",
        "schedule_times",
        "start_date",
        "timezone",
        "status",
        "created_by",
        "created_at",
        "updated_at",
    ],
    {
        "_id": OBJECT_ID,
        "patient_user_id": OBJECT_ID,
        "name": {"bsonType": "string", "minLength": 1, "maxLength": 200},
        "dosage_text": {"bsonType": "string", "minLength": 1, "maxLength": 200},
        "frequency_text": {"bsonType": "string", "maxLength": 200},
        "schedule_times": {
            "bsonType": "array",
            "minItems": 1,
            "items": CLOCK_TIME_STRING,
        },
        "start_date": DATE_ONLY_STRING,
        "end_date": DATE_ONLY_STRING,
        "timezone": TIME_ZONE_STRING,
        "instructions": {"bsonType": "string", "maxLength": 2000},
        "status": {"enum": list(MEDICATION_STATUS_VALUES)},
        "attachments": ATTACHMENT_ARRAY,
        "created_by": OBJECT_ID,
        "created_at": UTC_DATE,
        "updated_at": UTC_DATE,
    },
)

APPOINTMENTS_SCHEMA = _schema(
    [
        "patient_user_id",
        "title",
        "scheduled_at",
        "timezone",
        "status",
        "created_by",
        "created_at",
        "updated_at",
    ],
    {
        "_id": OBJECT_ID,
        "patient_user_id": OBJECT_ID,
        "title": {"bsonType": "string", "minLength": 1, "maxLength": 200},
        "clinician_name": {"bsonType": "string", "maxLength": 200},
        "location": {"bsonType": "string", "maxLength": 300},
        "scheduled_at": UTC_DATE,
        "timezone": TIME_ZONE_STRING,
        "duration_minutes": {"bsonType": "int", "minimum": 1, "maximum": 1440},
        "notes": {"bsonType": "string", "maxLength": 2000},
        "status": {"enum": list(APPOINTMENT_STATUS_VALUES)},
        "cancelled_at": UTC_DATE,
        "attachments": ATTACHMENT_ARRAY,
        "created_by": OBJECT_ID,
        "created_at": UTC_DATE,
        "updated_at": UTC_DATE,
    },
)

CARE_PLANS_SCHEMA = _schema(
    [
        "patient_user_id",
        "title",
        "status",
        "created_by",
        "created_at",
        "updated_at",
    ],
    {
        "_id": OBJECT_ID,
        "patient_user_id": OBJECT_ID,
        "title": {"bsonType": "string", "minLength": 1, "maxLength": 200},
        "description": {"bsonType": "string", "maxLength": 4000},
        "status": {"enum": list(CARE_PLAN_STATUS_VALUES)},
        "attachments": ATTACHMENT_ARRAY,
        "created_by": OBJECT_ID,
        "created_at": UTC_DATE,
        "updated_at": UTC_DATE,
    },
)

FOLLOW_UPS_SCHEMA = _schema(
    [
        "patient_user_id",
        "care_plan_id",
        "title",
        "due_at",
        "timezone",
        "status",
        "created_by",
        "created_at",
        "updated_at",
    ],
    {
        "_id": OBJECT_ID,
        "patient_user_id": OBJECT_ID,
        "care_plan_id": OBJECT_ID,
        "title": {"bsonType": "string", "minLength": 1, "maxLength": 200},
        "notes": {"bsonType": "string", "maxLength": 2000},
        "due_at": UTC_DATE,
        "timezone": TIME_ZONE_STRING,
        "status": {"enum": list(FOLLOW_UP_STATUS_VALUES)},
        "completed_at": UTC_DATE,
        "created_by": OBJECT_ID,
        "created_at": UTC_DATE,
        "updated_at": UTC_DATE,
    },
)

NOTIFICATIONS_SCHEMA = _schema(
    [
        "user_id",
        "patient_user_id",
        "type",
        "title",
        "message",
        "related_id",
        "scheduled_for",
        "timezone",
        "status",
        "created_at",
        "updated_at",
    ],
    {
        "_id": OBJECT_ID,
        "user_id": OBJECT_ID,
        "patient_user_id": OBJECT_ID,
        "type": {"enum": list(NOTIFICATION_TYPE_VALUES)},
        "title": {"bsonType": "string", "minLength": 1, "maxLength": 200},
        "message": {"bsonType": "string", "minLength": 1, "maxLength": 1000},
        "related_id": OBJECT_ID,
        "scheduled_for": UTC_DATE,
        "timezone": TIME_ZONE_STRING,
        "status": {"enum": list(NOTIFICATION_STATUS_VALUES)},
        "read_at": UTC_DATE,
        "created_at": UTC_DATE,
        "updated_at": UTC_DATE,
    },
)

REPORTS_SCHEMA = _schema(
    [
        "patient_user_id",
        "title",
        "report_type",
        "summary",
        "recorded_at",
        "timezone",
        "caregiver_visible",
        "created_by",
        "created_at",
        "updated_at",
    ],
    {
        "_id": OBJECT_ID,
        "patient_user_id": OBJECT_ID,
        "title": {"bsonType": "string", "minLength": 1, "maxLength": 200},
        "report_type": {"enum": list(REPORT_TYPE_VALUES)},
        "summary": {"bsonType": "string", "minLength": 1, "maxLength": 4000},
        "findings": {"bsonType": "string", "maxLength": 4000},
        "clinician_name": {"bsonType": "string", "maxLength": 200},
        "facility": {"bsonType": "string", "maxLength": 200},
        "recorded_at": UTC_DATE,
        "timezone": TIME_ZONE_STRING,
        "caregiver_visible": {"bsonType": "bool"},
        "notes": {"bsonType": "string", "maxLength": 2000},
        "attachments": ATTACHMENT_ARRAY,
        "created_by": OBJECT_ID,
        "created_at": UTC_DATE,
        "updated_at": UTC_DATE,
    },
)

ACCESS_LOGS_SCHEMA = _schema(
    [
        "patient_user_id",
        "accessor_user_id",
        "accessor_role",
        "resource_type",
        "access_mode",
        "accessed_at",
    ],
    {
        "_id": OBJECT_ID,
        "patient_user_id": OBJECT_ID,
        "accessor_user_id": OBJECT_ID,
        "accessor_role": {"enum": list(ROLE_VALUES)},
        "resource_type": {"bsonType": "string", "minLength": 1, "maxLength": 80},
        "resource_id": OBJECT_ID,
        "access_mode": {"enum": list(ACCESS_MODE_VALUES)},
        "reason": {"bsonType": "string", "maxLength": 500},
        "accessed_at": UTC_DATE,
    },
)

UPLOADS_SCHEMA = _schema(
    [
        "patient_user_id",
        "uploaded_by",
        "filename",
        "stored_name",
        "content_type",
        "size_bytes",
        "created_at",
    ],
    {
        "_id": OBJECT_ID,
        "patient_user_id": OBJECT_ID,
        "uploaded_by": OBJECT_ID,
        "category": {"enum": list(UPLOAD_CATEGORY_VALUES)},
        "filename": {"bsonType": "string", "minLength": 1, "maxLength": 255},
        "stored_name": {"bsonType": "string", "minLength": 1, "maxLength": 255},
        "content_type": {"bsonType": "string", "minLength": 1, "maxLength": 120},
        "size_bytes": {"bsonType": "int", "minimum": 0},
        "created_at": UTC_DATE,
    },
)

COLLECTION_SCHEMAS = {
    USERS: USERS_SCHEMA,
    PATIENTS: PATIENTS_SCHEMA,
    CAREGIVER_LINKS: CAREGIVER_LINKS_SCHEMA,
    MEDICATIONS: MEDICATIONS_SCHEMA,
    APPOINTMENTS: APPOINTMENTS_SCHEMA,
    CARE_PLANS: CARE_PLANS_SCHEMA,
    FOLLOW_UPS: FOLLOW_UPS_SCHEMA,
    NOTIFICATIONS: NOTIFICATIONS_SCHEMA,
    REPORTS: REPORTS_SCHEMA,
    ACCESS_LOGS: ACCESS_LOGS_SCHEMA,
    UPLOADS: UPLOADS_SCHEMA,
}
