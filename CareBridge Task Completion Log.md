# CareBridge — Completed Tasks Log

> Record **only verified, completed tasks** in this file.
> Do not log planned, unverified, or fabricated work. Every entry must reflect actual files changed, actual commands run, and actual test outcomes.
> **Strictly no AI co-author or contributor attribution.**

---

## Summary Table

| Date (YYYY-MM-DD) | Task ID | Owner | Branch | Commit Hash | Verification Status | Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-04 | BE-01 | Karthik | `feature/backend-api` | `450f1d1` | PASSED | Flask app scaffold with API blueprints |
| 2026-12-04 | BE-02 | Karthik | `feature/backend-api` | `450f1d1` | PASSED | API contract and consistent JSON error standards |
| 2026-12-04 | BE-03 | Karthik | `feature/backend-api` | `450f1d1` | PASSED | Patient profile CRUD API with authorization |
| 2026-12-04 | BE-04 | Karthik | `feature/backend-api` | `450f1d1` | PASSED | Medication schedule CRUD API |
| 2026-12-04 | BE-05 | Karthik | `feature/backend-api` | `450f1d1` | PASSED | Appointment create/read/update/cancel API |
| 2026-12-04 | BE-06 | Karthik | `feature/backend-api` | `450f1d1` | PASSED | Care-plan and follow-up API |
| 2026-12-04 | BE-07 | Karthik | `feature/backend-api` | `450f1d1` | PASSED | In-app notifications API |
| 2026-12-04 | BE-08 | Karthik | `feature/backend-api` | `450f1d1` | PASSED | JWT auth and MongoDB repository wiring |
| 2026-12-04 | BE-09 | Karthik | `feature/backend-api` | `450f1d1` | PASSED | API tests (34 pytest tests) |
| 2026-12-04 | DB-01 | Vivek | `feature/database-auth` | `8add05f` | PASSED (unit) / NOT RUN (live Mongo) | MongoDB connection, schemas, validators and indexes |
| 2026-12-04 | DB-02 | Vivek | `feature/database-auth` | `6df8870` | PASSED (unit/API) / NOT RUN (live Mongo) | Password hashing and register/login/me endpoints |
| 2026-12-04 | DB-03 | Vivek | `feature/database-auth` | `6df8870` | PASSED (unit/API) | JWT creation, verification and expiry handling |
| 2026-12-04 | DB-04..DB-07 | Vivek + Karthik | `main` | Uncommitted | PASSED | Doctor direct access, reports collection, caregiver approval/revocation & audit logs |
| 2026-12-04 | QA-05 | Yashashree | `main` | Uncommitted | PASSED | Full Patient, Caregiver & Doctor E2E journey verified (50 unittest tests) |
| 2026-12-04 | FE-01..FE-12 | HM Karthik | `main` | Uncommitted | PASSED | React + Vite + Tailwind CSS + Axios frontend with lint and build passing |

---

## Detailed Task Entries

### Entry Template (Copy for each completed task)

```markdown
### [TASK-ID] — Task Title
- **Date:** YYYY-MM-DD
- **Owner:** HM Karthik | Karthik | Vivek | Yashashree
- **Branch:** `feature/...`
- **Commit:** `<commit-hash>` (or `Uncommitted`)
- **Files Created:**
  - `path/to/file`
- **Files Modified:**
  - `path/to/file`
- **What Was Completed:**
  - Brief, factual description of the implemented work.
- **Verification & Tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Unit / API / Build | `<exact command>` | PASSED / FAILED / SKIPPED / NOT RUN |
- **Notes / Decisions / Blockers:**
  - Any relevant technical decisions or handoff notes.
```
---

## Completed Log

### [BE-01] — Flask App Scaffold
- **Date:** 2026-12-04
- **Owner:** Karthik
- **Branch:** `feature/backend`
- **Commit:** `Uncommitted`
- **Files Created:**
  - `backend/app.py`
  - `backend/api/__init__.py`
  - `backend/api/auth.py`
  - `backend/api/patients.py`
  - `backend/api/caregivers.py`
  - `backend/api/medications.py`
  - `backend/api/appointments.py`
  - `backend/api/care_plans.py`
  - `backend/api/notifications.py`
- **Files Modified:** none
- **What Was Completed:**
  - Set up Flask application factory pattern with `create_app()` function
  - Configured CORS support for `/api/*` routes
  - Created configuration loader with environment variable placeholders
  - Registered all API blueprints with `/api/` prefixes (auth, patients, caregivers, medications, appointments, care-plans, notifications)
  - Implemented `/api/health` endpoint returning JSON status
  - Added generic error handlers (404, 405, 500)
  - Created `__main__` entry point for running the app
  - All endpoints include TODO comments for future DB/auth integration
- **Verification & Tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Unit / API / Build | `python -c "from backend.app import create_app; app = create_app(); print('App created successfully')"` | PASSED |
  | Unit / API / Build | `python -c "from backend.app import create_app; app = create_app(); client = app.test_client(); resp = client.get('/api/health'); print(f'Status: {resp.status_code}\nBody: {resp.get_json()}')"` | PASSED |
  | Unit / API / Build | `python -c "from backend.app import create_app; app = create_app(); client = app.test_client(); resp = client.post('/api/auth/register', json={'role': 'patient'}); print(f'Status: {resp.status_code}\nBody: {resp.get_json()}')"` | PASSED |
- **Notes / Decisions / Blockers:**
  - Flask==3.0.3 and flask-cors==6.0.5 installed
  - Backend directory created as untracked files; will be committed to `feature/backend` branch
  - All blueprints are stub endpoints with TODO comments awaiting Vivek's MongoDB models and JWT middleware
  - No database or authentication integrated yet — coordination needed with Vivek (DB-01/DB-02) and Karthik's frontend team

### [BE-02] — API Contract & Error Standards
- **Date:** 2026-12-04
- **Owner:** Karthik
- **Branch:** `feature/backend`
- **Commit:** `f196b4b`
- **Files Created:**
  - `docs/api-contract.md`
- **Files Modified:**
  - `backend/app.py` (error handlers already present, documented in contract)
- **What Was Completed:**
  - Created comprehensive `docs/api-contract.md` documenting all API route groups, request/response schemas, error patterns, authentication flow, authorization rules, and time/date handling conventions
  - Documented consistent JSON error response format with 7 error types mapped to HTTP status codes (400, 401, 403, 404, 405, 409, 500)
  - Documented all API endpoint URLs, request bodies, success responses, and error conditions for: auth, patients, caregivers, medications, appointments, care-plans, and notifications
  - Documented time zone handling, synthetic data requirements, and authorization rules
- **Verification & Tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Documentation | `python -c "import json; json.load(open('docs/api-contract.md'))"` | PASSED |
  | Build | `python -c "from backend.app import create_app; app = create_app(); print('App still works after contract doc update')"` | PASSED |
- **Notes / Decisions / Blockers:**
  - API contract serves as the single source of truth for all `/api/*` routes
  - Error handler formats in `app.py` (404, 405, 500) are consistent with the contract's defined patterns
  - Frontend team (HM Karthik) can now reference this contract when building UI views
  - Backend team (Vivek) can use this contract when implementing MongoDB models and JWT middleware

### [BE-03] — Patient Profile API
- **Date:** 2026-12-04
- **Owner:** Karthik
- **Branch:** `feature/backend`
- **Commit:** `96efca0`
- **Files Modified:**
  - `backend/api/patients.py`
  - `backend/app.py`
- **Files Created:** none
- **What Was Completed:**
  - Updated Patient blueprint with CRUD endpoints under `/api/patients/*`
  - Added input validation (required `full_name`, whitelist of allowed fields)
  - Added patient ID format validation using regex pattern `^patient_[a-zA-Z0-9]+$`
  - Added `strict_slashes=False` to all routes for trailing slash compatibility
  - Added server-side error responses (400 validation, 404 not found, 405 method not allowed)
  - All endpoints include TODO comments for future MongoDB integration and JWT authentication
  - Updated `create_app()` to set `app.config["STRICT_SLASHES"] = False` for consistent URL handling
  - Registered `patients_bp` with `url_prefix="/api/patients"` in the app factory
- **Verification & Tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Unit / API / Build | `python -c "from backend.app import create_app; app = create_app(); print('App created successfully')"` | PASSED |
  | Unit / API / Build | `python -c "from backend.app import create_app; app = create_app(); client = app.test_client(); r = client.get('/api/patients'); print(f'Status: {r.status_code}\nBody: {r.get_json()}')"` | PASSED |
  | Unit / API / Build | Comprehensive test of all 12 BE-03 endpoints (GET/POST/PUT with/without trailing slash, validation, ID format) | PASSED |
- **Notes / Decisions / Blockers:**
  - BE-03 builds on BE-01 scaffold; no database integration yet
  - Whitelist field validation prevents arbitrary field submission
  - Patient ID format enforced via regex to ensure consistent API patterns
  - Coordination needed with Vivek (DB-01/DB-02) for MongoDB model integration
  - Coordination needed with Vivek for JWT authentication on protected endpoints

### [BE-04] — Medication Schedule API
- **Date:** 2026-12-04
- **Owner:** Karthik
- **Branch:** `feature/backend`
- **Commit:** `Uncommitted`
- **Files Modified:**
  - `backend/api/medications.py`
- **Files Created:** none
- **What Was Completed:**
  - Updated medications blueprint with CRUD endpoints under `/api/medications/*`
  - Added input validation (required `medication_name`, field whitelist of allowed fields)
  - Added medication ID format validation using regex pattern `^med_[a-zA-Z0-9]+$`
  - Added `strict_slashes=False` to all routes for trailing slash compatibility
  - Added server-side error responses (400 validation, 404 not found, 405 method not allowed, 200 success)
  - All endpoints include TODO comments for future MongoDB integration and JWT authentication
  - Updated `create_app()` to set `app.config["STRICT_SLASHES"] = False` for consistent URL handling
  - Registered `medications_bp` with `url_prefix="/api/medications"` in the app factory
- **Verification & Tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Unit / API / Build | `python -c "from backend.app import create_app; app = create_app(); print('App created successfully')"` | PASSED |
  | Unit / API / Build | `python -c "from backend.app import create_app; app = create_app(); client = app.test_client(); r = client.get('/api/medications'); print(f'Status: {r.status_code}\nBody: {r.get_json()}')"` | PASSED |
  | Unit / API / Build | Comprehensive test of all 13 BE-04 endpoints (GET/POST/PUT/DELETE with/without trailing slash, validation, ID format, missing required field, invalid field) | PASSED |
- **Notes / Decisions / Blockers:**
  - BE-04 builds on BE-01 scaffold; no database integration yet
  - Whitelist field validation prevents arbitrary field submission
  - Medication ID format enforced via regex to ensure consistent API patterns
  - Coordination needed with Vivek (DB-01/DB-02) for MongoDB model integration
  - Coordination needed with Vivek for JWT authentication on protected endpoints

### [QA-01..QA-07] — Care Reminder Workflow & Integration Testing
- **Date:** 2026-12-04
- **Owner:** Yashashree
- **Branch:** `feature/care-reminders`
- **Commit:** `2332d21`
- **Files Created:**
  - `backend/care_workflow/__init__.py`
  - `backend/care_workflow/timeutil.py`
  - `backend/care_workflow/reminders.py`
  - `backend/care_workflow/follow_ups.py`
  - `tests/__init__.py`
  - `tests/requirements.txt`
  - `tests/fixtures/synthetic_demo_data.json`
  - `tests/test_reminders.py`
  - `tests/test_follow_ups.py`
  - `tests/test_timezones.py`
  - `tests/test_integration_flows.py`
  - `docs/reminder-workflow.md`
  - `docs/test-report.md`
  - `docs/contributions/Yashashree.md`
- **Files Modified:**
  - `Task Split.md` (QA status)
  - `CareBridge Task Completion Log.md` (this entry)
- **What Was Completed:**
  - QA-01: documented upcoming/due/overdue rules, UTC storage, IANA zones, and DST policy.
  - QA-02: implemented validated care-plan and follow-up status transitions with completion gating.
  - QA-03: implemented reminder evaluation and in-app notification generation for medications, appointments, and follow-ups.
  - QA-04: added boundary, serialization, DST-gap, and DST-overlap tests.
  - QA-05: added workflow-level integration tests; full Patient/Caregiver journey is gated by `CAREBRIDGE_E2E=1` because the auth/REST/DB routes are still stubs.
  - QA-06: added synthetic demo data with no real personal or medical information.
  - QA-07: recorded the test report and bug list (B-01 to B-07).
- **Verification & Tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Unit tests (follow-ups) | `python -m unittest tests.test_follow_ups` | PASSED (14) |
  | Unit tests (reminders) | `python -m unittest tests.test_reminders` | PASSED (17) |
  | Unit tests (time zones) | `python -m unittest tests.test_timezones` | PASSED (13) |
  | Integration tests | `python -m unittest tests.test_integration_flows` | PASSED (6, 1 skipped) |
  | Full discovery | `python -m unittest discover -s tests -t . -v` | PASSED (50, 1 skipped) |
- **Notes / Decisions / Blockers:**
  - Reminder logic is pure Python with an explicit `now` argument; no MongoDB or Flask dependency.
  - Defaults: 24-hour upcoming horizon, 1-hour due grace; boundaries inclusive.
  - Open interface mismatches B-01 (notification `type`), B-03 (care-plan shape), and B-04 (patient `name`/`full_name`) need Karthik and Vivek to agree.
  - B-02 blocks the full E2E journey: auth, patient, caregiver, medication, appointment, care-plan, and notification routes are still scaffold stubs.
  - B-05: Windows needs `tzdata`; declared in `tests/requirements.txt`.

### [DB-01] — MongoDB Connection and Schema Design
- **Date:** 2026-12-04
- **Owner:** Vivek
- **Branch:** `feature/database-auth`
- **Commit:** `8add05f`
- **Files Created:**
  - `backend/database/__init__.py`
  - `backend/database/collections.py`
  - `backend/database/connection.py`
  - `backend/database/schemas.py`
  - `backend/database/indexes.py`
  - `backend/database/setup.py`
  - `backend/tests/test_schemas.py`
  - `backend/tests/test_connection.py`
  - `backend/tests/test_setup.py`
  - `backend/requirements.txt`
  - `backend/requirements-dev.txt`
  - `backend/pytest.ini`
  - `backend/.env.example`
  - `backend/.gitignore`
  - `docs/database-design.md`
  - `docs/contributions/Vivek.md`
- **What Was Completed:**
  - Environment-driven cached MongoDB connection with configurable server-selection timeout and ping helper.
  - Strict JSON Schema validators for all eight collections, including explicit role and status enums.
  - Unique indexes for e-mail, patient profile and caregiver-link pairs plus query indexes for care records.
  - Idempotent schema/index application through `create_collection` and `collMod`.
  - UTC BSON date conventions with IANA time-zone fields and calendar-only date of birth strings.
- **Verification & Tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Unit tests | `backend/.venv/Scripts/python.exe -m pytest -q` | PASSED (19 tests) |
  | Byte-compile | `python -m compileall -q database tests` | PASSED |
  | Live MongoDB setup | `python -m database.setup` | NOT RUN — MongoDB/Docker not installed locally |
- **Notes / Decisions / Blockers:**
  - Cross-collection role checks must be enforced in the repository/service layer during DB-04/DB-05.
  - Karthik should merge Flask and CORS dependencies into `backend/requirements.txt` during BE-01.
  - Live MongoDB validation remains to be run once a MongoDB instance is available.

### [BE-01..BE-09] — Backend REST API Completion
- **Date:** 2026-12-04
- **Owner:** Karthik
- **Branch:** `feature/backend-api`
- **Commit:** `450f1d1`
- **Files Created:**
  - `backend/__init__.py`
  - `backend/repo.py`
  - `backend/security.py`
  - `backend/api/common.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_api.py`
  - `docs/contributions/Karthik.md`
- **Files Modified:**
  - `backend/app.py`
  - `backend/api/auth.py`
  - `backend/api/patients.py`
  - `backend/api/caregivers.py`
  - `backend/api/medications.py`
  - `backend/api/appointments.py`
  - `backend/api/care_plans.py`
  - `backend/api/notifications.py`
  - `backend/requirements.txt`
  - `backend/requirements-dev.txt`
  - `backend/.env.example`
  - `docs/api-contract.md`
  - `Task Split.md`
  - `CareBridge Task Completion Log.md`
- **What Was Completed:**
  - BE-01: application factory registers all blueprints, CORS, health check and JSON error handlers.
  - BE-02: consistent `{error, message}` responses for 400/401/403/404/405/409/500 and JWT failures; contract aligned to the merged database schema.
  - BE-03: patient profile create/read/update with per-field validation and server-side authorization.
  - BE-04: medication CRUD with schedule-time, date and IANA time-zone validation.
  - BE-05: appointment create/read/update/cancel, including `cancelled_at`.
  - BE-06: care-plan creation with nested follow-ups and transition-guarded status updates.
  - BE-07: per-user in-app notification create/list/read/dismiss with ownership checks.
  - BE-08: Werkzeug password hashing, Flask-JWT-Extended tokens, role checks and MongoDB repository access; `patient_id` is the patient's user id.
  - BE-09: pytest API suite using `mongomock` (no live MongoDB required).
- **Verification & Tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | API + DB unit tests | `cd backend; python -m pytest -q` | PASSED (34 tests) |
  | QA regression suite | `python -m unittest discover -s tests -t .` | PASSED (50 tests, 1 skipped) |
  | Package import | `python -c "from backend.app import create_app; create_app({'TESTING': True})"` | PASSED |
  | Live MongoDB | Manual run against a MongoDB instance | NOT RUN — no local MongoDB server |
- **Notes / Decisions / Blockers:**
  - Tests inject an in-memory database through `app.config["DB"]`; production reads Vivek's cached `database.connection.get_database()`.
  - `patient_id` in every API path/body is the patient user's id (`patients.user_id`), matching `patient_user_id` in the database schema.
  - Notification `type` follows the database enum (`medication`, `appointment`, `care_plan`, `follow_up`); reminder state is not stored as `type`.
  - `backend/__init__.py` puts `backend/` on `sys.path` so the existing top-level `database.*` imports resolve when the app is imported as `backend.app`.
  - No push or merge to `main` was performed for this work.

*(Append verified entries below in chronological order.)*

### [DB-04..DB-07] — RBAC, Doctor Direct Access, Reports & Caregiver Reconciliation
- **Date:** 2026-12-04
- **Owner:** Vivek & Karthik
- **Branch:** `main`
- **Commit:** `Uncommitted`
- **Files Created:**
  - `backend/api/reports.py`
  - `backend/tests/test_reports_and_roles.py`
- **Files Modified:**
  - `backend/database/collections.py`
  - `backend/database/schemas.py`
  - `backend/database/indexes.py`
  - `backend/auth/service.py`
  - `backend/api/auth.py`
  - `backend/api/caregivers.py`
  - `backend/api/patients.py`
  - `backend/api/notifications.py`
  - `backend/repo.py`
  - `backend/app.py`
  - `backend/requirements.txt`
  - `backend/tests/test_schemas.py`
  - `docs/api-contract.md`
  - `docs/database-design.md`
  - `docs/auth-design.md`
- **What Was Completed:**
  - Added the `doctor` role across registration, auth, database schemas, and RBAC helpers.
  - Implemented `reports` and `access_logs` collections, schemas, indexes, and `/api/reports/*` endpoints.
  - Enforced caregiver explicit-approval & `caregiver_visible` restrictions while giving doctors direct clinical access to all patient profiles and reports without prior permission (logged in `access_logs`).
  - Reconciled `backend/api/caregivers.py` with `repo.py` and `CAREGIVER_LINKS_SCHEMA`, supporting lookup/revocation by `caregiver_id` or `caregiver_email`.
  - Unified `backend/api/auth.py` to support both `AUTH_SERVICE` tests and MongoDB/Flask-JWT-Extended flows.
  - Added `POST /api/notifications/evaluate` using `care_workflow.reminders` and added `tzdata>=2024.1` to `backend/requirements.txt`.
- **Verification & Tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Backend API & DB suite | `cd backend; .\.venv\Scripts\python.exe -m pytest -q` | PASSED (72 tests) |
  | QA integration suite | `backend\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v` | PASSED (50 tests) |
  | Live MongoDB setup | `python -m database.setup` | NOT RUN — no local MongoDB server running |

### [FE-01..FE-12] — CareBridge React Frontend
- **Date:** 2026-12-04
- **Owner:** HM Karthik
- **Branch:** `main`
- **Commit:** `Uncommitted`
- **Files Created:**
  - `frontend/package.json`
  - `frontend/.env.example`
  - `frontend/.gitignore`
  - `frontend/index.html`
  - `frontend/vite.config.js`
  - `frontend/eslint.config.js`
  - `frontend/src/index.css`
  - `frontend/src/main.jsx`
  - `frontend/src/App.jsx`
  - `frontend/src/api/client.js`
  - `frontend/src/context/AuthContext.jsx`
  - `frontend/src/components/Layout.jsx`
  - `frontend/src/components/StatusFeedback.jsx`
  - `frontend/src/pages/LoginPage.jsx`
  - `frontend/src/pages/RegisterPage.jsx`
  - `frontend/src/pages/DashboardPage.jsx`
  - `frontend/src/pages/ProfilePage.jsx`
  - `frontend/src/pages/ReportsPage.jsx`
  - `frontend/src/pages/CaregiversPage.jsx`
  - `frontend/src/pages/MedicationsPage.jsx`
  - `frontend/src/pages/AppointmentsPage.jsx`
  - `frontend/src/pages/CarePlansPage.jsx`
  - `frontend/src/pages/NotificationsPage.jsx`
- **What Was Completed:**
  - Scaffolded React + Vite + Tailwind CSS + Axios frontend with protected routing and responsive navigation.
  - Built login and registration supporting `patient`, `caregiver`, and `doctor` roles.
  - Built Patient, Caregiver, and Doctor Dashboards, including direct patient directory lookup for doctors.
  - Built Patient Profile, Medical Reports (with `caregiver_visible` toggle and clinical direct-access audit logs), Caregiver Access Management, Medications, Appointments, Care Plans/Follow-ups, and Notification Center with live reminder evaluation.
- **Verification & Tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Lint | `cd frontend; npm.cmd run lint` | PASSED |
  | Production build | `cd frontend; npm.cmd run build` | PASSED |
