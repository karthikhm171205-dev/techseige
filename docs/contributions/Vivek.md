# Vivek — Contribution Log

> Database and authentication workstream (`feature/database-auth`).
> Only verified work is recorded here.

## 2026-12-04 — DB-01: MongoDB Connection and Schema Design

- **Branch:** `feature/database-auth`
- **Commit:** `8add05f`
- **Files created:**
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
- **What was completed:**
  - Environment-driven, cached MongoDB connection management with a configurable timeout and ping helper.
  - Canonical collection names for users, patients, caregiver links, medications, appointments, care plans, follow-ups and notifications.
  - Strict MongoDB JSON Schema validators for every collection, including role, status and notification-type enums.
  - Declarative indexes with unique constraints for e-mail, patient profile and caregiver-link pairs.
  - Idempotent schema/index setup using `create_collection` and `collMod`.
  - Date/time convention: UTC BSON dates plus IANA time-zone strings; calendar-only date of birth stored as `YYYY-MM-DD`.
- **Verification and tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Unit tests | `backend/.venv/Scripts/python.exe -m pytest -q` | PASSED (19 tests) |
  | Byte-compile | `python -m compileall -q database tests` | PASSED |
  | Live MongoDB setup | `python -m database.setup` | NOT RUN — MongoDB/Docker not installed locally |
- **Decisions / handoff:**
  - Cross-collection role checks must be enforced in the repository/service layer during DB-04/DB-05.
  - Karthik should merge Flask and CORS dependencies into `backend/requirements.txt` during BE-01.
  - Live MongoDB validation and `database.setup` remain to be run once a MongoDB instance is available.

## 2026-12-04 — DB-02: Password Hashing and User Auth

- **Branch:** `feature/database-auth`
- **Commit:** `6df8870`
- **Files created:**
  - `backend/auth/__init__.py`
  - `backend/auth/passwords.py`
  - `backend/auth/repository.py`
  - `backend/auth/service.py`
  - `backend/tests/test_passwords.py`
  - `backend/tests/test_auth_api.py`
  - `docs/auth-design.md`
- **Files modified:**
  - `backend/api/auth.py`
  - `backend/requirements.txt`
  - `backend/.env.example`
- **What was completed:**
  - Salted password hashing and verification using Werkzeug's maintained implementation.
  - MongoDB user repository for creating users and finding them by e-mail or ID.
  - Registration validation (name, e-mail format, password length, role, field whitelist) with normalized lowercase e-mail.
  - `/api/auth/register`, `/api/auth/login` and `/api/auth/me` implemented against the agreed API contract.
  - Generic `401` message for unknown e-mail, wrong password and inactive accounts to avoid account enumeration.
  - `AUTH_SERVICE` injection hook so API tests run without a live MongoDB.
- **Verification and tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Password/API tests | `backend/.venv/Scripts/python.exe -m pytest -q tests/test_passwords.py tests/test_auth_api.py` | PASSED |
  | Full backend suite | `backend/.venv/Scripts/python.exe -m pytest -q` | PASSED (53 tests) |
  | Live MongoDB auth flow | register/login against MongoDB | NOT RUN — no MongoDB server available locally |
- **Decisions / handoff:**
  - Default `AuthService` uses the MongoDB `users` collection; tests inject an in-memory repository.
  - Cross-collection role checks remain in DB-04/DB-05; this task enforces role values only.
  - Live registration/login verification remains once a MongoDB instance is available.

## 2026-12-04 — DB-03: JWT Lifecycle

- **Branch:** `feature/database-auth`
- **Commit:** `6df8870`
- **Files created:**
  - `backend/auth/tokens.py`
  - `backend/tests/test_tokens.py`
- **Files modified:**
  - `backend/api/auth.py`
  - `backend/requirements.txt`
  - `backend/.env.example`
  - `docs/auth-design.md`
- **What was completed:**
  - HS256 JWT access-token creation with `sub`, `role`, `type`, `iat` and `exp` claims.
  - Signature, expiry and required-claim verification with explicit `TokenError` failures.
  - Environment-based signing secret (`JWT_SECRET_KEY`) and configurable lifetime (`JWT_ACCESS_TOKEN_EXPIRES`, default 3600 seconds).
  - Login issues a signed access token; `/api/auth/me` requires and verifies the Bearer token.
  - Tests cover round-trip claims, expired tokens, wrong secret, tampered/malformed tokens, missing secret and invalid expiry configuration.
- **Verification and tests:**
  | Check | Command | Result |
  | :--- | :--- | :--- |
  | Token tests | `backend/.venv/Scripts/python.exe -m pytest -q tests/test_tokens.py` | PASSED |
  | Full backend suite | `backend/.venv/Scripts/python.exe -m pytest -q` | PASSED (53 tests) |
- **Decisions / handoff:**
  - DB-04 and DB-06 should reuse `decode_access_token` and its `sub`/`role` claims.
  - `JWT_SECRET_KEY` must be set to a long random value in every real environment; only a placeholder is committed.

## 2026-12-04 — DB-04..DB-07: RBAC, Doctor Direct Access, Reports Schema & Security Tests

- **Files modified / created:**
  - `backend/database/collections.py`, `backend/database/schemas.py`, `backend/database/indexes.py`
  - `backend/auth/service.py`, `backend/api/auth.py`, `backend/api/caregivers.py`
  - `backend/repo.py`, `backend/tests/test_schemas.py`, `backend/tests/test_reports_and_roles.py`
  - `docs/database-design.md`, `docs/auth-design.md`
- **What was completed:**
  - Extended `ROLE_VALUES` to `("patient", "caregiver", "doctor")` across schemas, auth service, and API routes.
  - Added strict MongoDB schemas and indexes for `reports` and `access_logs`.
  - Reconciled `backend/api/caregivers.py` with `CAREGIVER_LINKS_SCHEMA` (supporting `caregiver_id` and `caregiver_email`, `active`/`revoked` status, and patient-only enforcement).
  - Enforced server-side resource guards (`can_access_patient`, `can_access_report`) so caregivers require explicit active approval and `caregiver_visible: true`, whereas doctors receive direct access without patient permission with audit logging.
- **Verification:** `cd backend; .\.venv\Scripts\python.exe -m pytest -q` — PASSED (72 tests).
