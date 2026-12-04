# Karthik — Backend & REST API Contribution

## Scope

Owned the Flask REST API (BE-01 to BE-09): application factory, contract and
error standards, patient/medication/appointment/care-plan/notification
resources, authentication and MongoDB integration, and the API test suite.

## Delivered

| Task | Delivered |
|---|---|
| BE-01 | Flask application factory, blueprint registration, CORS, `/api/health` |
| BE-02 | `docs/api-contract.md` aligned to the merged database schema; consistent JSON errors |
| BE-03 | `/api/patients/*` create/read/update with authorization |
| BE-04 | `/api/medications/*` CRUD with schedule/time-zone validation |
| BE-05 | `/api/appointments/*` create/read/update/cancel |
| BE-06 | `/api/care-plans/*` with nested follow-ups and guarded transitions |
| BE-07 | `/api/notifications/*` for the current user's in-app notifications |
| BE-08 | Werkzeug password hashing, Flask-JWT-Extended tokens, role and patient-access checks, MongoDB repository access |
| BE-09 | pytest API suite on `mongomock` |

## Key files

- `backend/app.py` — application factory and error handlers.
- `backend/security.py` — password hashing, JWT setup and `auth_required`.
- `backend/repo.py` — database access, serializers and patient authorization.
- `backend/api/*.py` — REST resources.
- `backend/tests/test_api.py` — API tests.

## Design decisions

- `patient_id` is the patient's **user id**, matching `patients.user_id` and
  `patient_user_id` on every patient-scoped collection.
- Tests inject an in-memory database through `app.config["DB"]`; production uses
  Vivek's cached `database.connection.get_database()`.
- `backend/__init__.py` puts `backend/` on `sys.path` so the existing top-level
  `database.*` imports resolve when the app is imported as `backend.app`.
- Notification `type` follows the database enum (`medication`, `appointment`,
  `care_plan`, `follow_up`).

## Verification

```
cd backend
python -m pytest -q
# 34 passed

cd ..
python -m unittest discover -s tests -t .
# Ran 50 tests — OK (skipped=1)
```

Live MongoDB execution was not run because no MongoDB server is available in
the development environment.

## Updates — Medical Reports, Direct Doctor Access & Reminder Evaluation

- Added `backend/api/reports.py` (`/api/reports/*` and `/api/reports/access-logs`), `GET /api/patients/directory`, and `POST /api/notifications/evaluate`.
- Updated `backend/repo.py`, `backend/api/patients.py`, `backend/api/caregivers.py`, `backend/api/auth.py`, and `backend/requirements.txt` (`tzdata>=2024.1`).
- Verified `cd backend; .\.venv\Scripts\python.exe -m pytest -q` (72 passed).
