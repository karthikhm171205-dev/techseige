# DB-06: Server-Side Resource Guard

## Authorisation Model

All patient-specific resources are protected by `can_access_patient(user, patient_id)` — the **database role** of the authenticated user is authoritative, not the JWT `role` claim.

## Guard Pattern

```python
from security import auth_required, current_user
from repo import can_access_patient

@bp.route("", methods=["GET"])
@auth_required
def list_resources():
    user = current_user()
    patient_id = request.args.get("patient_id")
    if patient_id is None or not can_access_patient(user, patient_id):
        return forbidden()
    # ... proceed
```

## Authorised Access Rules

| Resource | Who can access | How |
|---|---|---|
| **Patients** | Patient own profile; linked caregiver; admin/403 otherwise | `can_access_patient(user, patient_id)` + role check at creation |
| **Medications** | Patient who created; linked caregiver via same guard | `can_access_patient(user, doc["patient_user_id"])` on GET/PUT/DELETE |
| **Appointments** | Patient who created; linked caregiver via same guard | `can_access_patient(user, doc["patient_user_id"])` on create/cancel/get |
| **Care Plans** | Patient who created; linked caregiver via same guard | `can_access_patient(user, plan["patient_user_id"])` on get/update/delete |
| **Notifications** | Notification owner only; caregiver can list linked notifications | `can_access_patient(user, target_id)` on read; `doc.get("user_id") != user["_id"]` on update/delete |

## Key Points

- **Never trust patient ID alone** — each request must be verified against the MongoDB user document.
- `current_user()` loads the user from DB on each request (via `auth_required` + `current_user`).
- `can_access_patient()` checks the `role` field stored in the user's MongoDB document.
- Caregiver access is granted only via explicit `/api/caregivers/*` links stored in the `caregiver_links` collection.
- Role claim in JWT token is **ignored** for authorisation — the DB role is the source of truth.

## Test Coverage

- `test_patient_profile_create_read_update_and_isolation` — patient cannot access another patient's profile (403)
- `test_medication_crud_and_patient_isolation` — other patient's medication returns 403
- `test_notifications_are_scoped_to_owner` — another patient's notification returns 403
- `test_caregiver_access_and_revoke` — caregiver can access linked patient; denied after revoke (403)