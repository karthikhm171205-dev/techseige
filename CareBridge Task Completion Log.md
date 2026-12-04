# CareBridge — Completed Tasks Log

> Record **only verified, completed tasks** in this file.
> Do not log planned, unverified, or fabricated work. Every entry must reflect actual files changed, actual commands run, and actual test outcomes.
> **Strictly no AI co-author or contributor attribution.**

---

## Summary Table

| Date (YYYY-MM-DD) | Task ID | Owner | Branch | Commit Hash | Verification Status | Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-04 | DB-01 | Vivek | `feature/database-auth` | Uncommitted | PASSED (unit) / NOT RUN (live Mongo) | MongoDB connection, schemas, validators and indexes |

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

### [DB-01] — MongoDB Connection and Schema Design
- **Date:** 2026-12-04
- **Owner:** Vivek
- **Branch:** `feature/database-auth`
- **Commit:** Uncommitted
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