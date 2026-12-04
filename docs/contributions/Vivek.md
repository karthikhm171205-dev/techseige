# Vivek — Contribution Log

> Database and authentication workstream (`feature/database-auth`).
> Only verified work is recorded here.

## 2026-12-04 — DB-01: MongoDB Connection and Schema Design

- **Branch:** `feature/database-auth`
- **Commit:** Uncommitted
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
