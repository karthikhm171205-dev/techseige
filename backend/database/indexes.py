"""Index definitions for CareBridge collections.

Index creation is idempotent. Unique indexes protect the authorization model:
one account per e-mail, one patient profile per user, and one caregiver link
per patient/caregiver pair.
"""

from pymongo import ASCENDING, DESCENDING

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

COLLECTION_INDEXES = {
    USERS: (
        ([("email", ASCENDING)], {"name": "uniq_users_email", "unique": True}),
        ([("role", ASCENDING)], {"name": "idx_users_role"}),
    ),
    PATIENTS: (
        ([("user_id", ASCENDING)], {"name": "uniq_patients_user_id", "unique": True}),
        (
            [("health_card_id", ASCENDING)],
            {"name": "uniq_patients_health_card_id", "unique": True, "sparse": True},
        ),
        ([("district", ASCENDING)], {"name": "idx_patients_district"}),
    ),
    CAREGIVER_LINKS: (
        (
            [("patient_user_id", ASCENDING), ("caregiver_user_id", ASCENDING)],
            {"name": "uniq_caregiver_links_pair", "unique": True},
        ),
        (
            [("caregiver_user_id", ASCENDING), ("status", ASCENDING)],
            {"name": "idx_caregiver_links_caregiver_status"},
        ),
        (
            [("patient_user_id", ASCENDING), ("status", ASCENDING)],
            {"name": "idx_caregiver_links_patient_status"},
        ),
    ),
    MEDICATIONS: (
        (
            [("patient_user_id", ASCENDING), ("status", ASCENDING)],
            {"name": "idx_medications_patient_status"},
        ),
        (
            [("patient_user_id", ASCENDING), ("start_date", ASCENDING)],
            {"name": "idx_medications_patient_start_date"},
        ),
    ),
    APPOINTMENTS: (
        (
            [("patient_user_id", ASCENDING), ("scheduled_at", ASCENDING)],
            {"name": "idx_appointments_patient_scheduled_at"},
        ),
        (
            [("patient_user_id", ASCENDING), ("status", ASCENDING)],
            {"name": "idx_appointments_patient_status"},
        ),
    ),
    CARE_PLANS: (
        (
            [("patient_user_id", ASCENDING), ("status", ASCENDING)],
            {"name": "idx_care_plans_patient_status"},
        ),
    ),
    FOLLOW_UPS: (
        (
            [("patient_user_id", ASCENDING), ("status", ASCENDING), ("due_at", ASCENDING)],
            {"name": "idx_follow_ups_patient_status_due_at"},
        ),
        (
            [("care_plan_id", ASCENDING)],
            {"name": "idx_follow_ups_care_plan_id"},
        ),
    ),
    NOTIFICATIONS: (
        (
            [("user_id", ASCENDING), ("status", ASCENDING), ("scheduled_for", ASCENDING)],
            {"name": "idx_notifications_user_status_scheduled_for"},
        ),
        (
            [("user_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "idx_notifications_user_created_at"},
        ),
        (
            [("patient_user_id", ASCENDING), ("type", ASCENDING)],
            {"name": "idx_notifications_patient_type"},
        ),
    ),
    REPORTS: (
        (
            [("patient_user_id", ASCENDING), ("recorded_at", DESCENDING)],
            {"name": "idx_reports_patient_recorded_at"},
        ),
        (
            [("patient_user_id", ASCENDING), ("caregiver_visible", ASCENDING)],
            {"name": "idx_reports_patient_caregiver_visible"},
        ),
    ),
    ACCESS_LOGS: (
        (
            [("patient_user_id", ASCENDING), ("accessed_at", DESCENDING)],
            {"name": "idx_access_logs_patient_accessed_at"},
        ),
        (
            [("accessor_user_id", ASCENDING), ("accessed_at", DESCENDING)],
            {"name": "idx_access_logs_accessor_accessed_at"},
        ),
    ),
    UPLOADS: (
        (
            [("patient_user_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "idx_uploads_patient_created_at"},
        ),
    ),
}
