"""Index definitions for CareBridge collections.

Index creation is idempotent. Unique indexes protect the authorization model:
one account per e-mail, one patient profile per user, and one caregiver link
per patient/caregiver pair.
"""

from pymongo import ASCENDING, DESCENDING

from database.collections import (
    APPOINTMENTS,
    CAREGIVER_LINKS,
    CARE_PLANS,
    FOLLOW_UPS,
    MEDICATIONS,
    NOTIFICATIONS,
    PATIENTS,
    USERS,
)

COLLECTION_INDEXES = {
    USERS: (
        ([("email", ASCENDING)], {"name": "uniq_users_email", "unique": True}),
        ([("role", ASCENDING)], {"name": "idx_users_role"}),
    ),
    PATIENTS: (
        ([("user_id", ASCENDING)], {"name": "uniq_patients_user_id", "unique": True}),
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
}
