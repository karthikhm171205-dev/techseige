# CareBridge — Database and Authentication Design (DB-01)

> Owner: Vivek. Scope: MongoDB connection management, collection schemas,
> validation rules and indexes. Authentication and authorization logic follow
> in DB-02 through DB-07.

## 1. Connection management

The persistence layer lives in `backend/database/`.

| Module | Purpose |
| :--- | :--- |
| `connection.py` | Loads environment variables, reuses one `MongoClient`, exposes the database handle and a `ping` health check. |
| `collections.py` | Canonical collection names used by every module. |
| `schemas.py` | MongoDB `$jsonSchema` validators for every collection. |
| `indexes.py` | Declarative index definitions, including unique indexes. |
| `setup.py` | Idempotent schema/index application (`collMod` for existing collections). |

Configuration is read from environment variables only. Real values are never committed.

| Variable | Required | Default | Purpose |
| :--- | :--- | :--- | :--- |
| `MONGO_URI` | Yes | — | MongoDB connection string. |
| `MONGO_DB_NAME` | No | `carebridge` | Database name. |
| `MONGO_SERVER_SELECTION_TIMEOUT_MS` | No | `5000` | Fail fast when MongoDB is unreachable. |

```bash
cd backend
cp .env.example .env
python -m database.setup
```

## 2. Collections

All timestamps are BSON dates stored in UTC. Calendar-only values such as
`date_of_birth` are stored as `YYYY-MM-DD` strings so a time-zone conversion
cannot move the calendar day. Every user-facing scheduled date/time also stores
an IANA `timezone` string; upcoming/due/overdue evaluation belongs to the
reminder workflow (QA-03).

| Collection | Purpose | Key references |
| :--- | :--- | :--- |
| `users` | Login identity and role (`patient`, `caregiver`, or `doctor`). | — |
| `patients` | Patient profile and medical-history records. | `user_id` → `users._id` |
| `caregiver_links` | Explicit patient-to-caregiver authorization and revocation. | `patient_user_id`, `caregiver_user_id`, `granted_by`, `revoked_by` → `users._id` |
| `medications` | Patient medication schedule records (clinician-supplied text only). | `patient_user_id`, `created_by` → `users._id` |
| `appointments` | Appointments and cancellation state. | `patient_user_id`, `created_by` → `users._id` |
| `care_plans` | Care-plan records and status. | `patient_user_id`, `created_by` → `users._id` |
| `follow_ups` | Follow-up tasks belonging to a care plan. | `patient_user_id`, `care_plan_id`, `created_by` → `users._id` |
| `notifications` | In-app notifications for a recipient. | `user_id`, `patient_user_id`, `related_id` → `users._id` |
| `reports` | Patient medical reports with `caregiver_visible` flag (doctors always have direct access). | `patient_user_id`, `created_by` → `users._id` |
| `access_logs` | Audit trail recording direct doctor override accesses and caregiver reads. | `patient_user_id`, `accessor_user_id` → `users._id` |
| `uploads` | Uploaded photos/PDFs for reports, medications, charts, appointments, and care plans. | `patient_user_id`, `uploaded_by` → `users._id` |

### Validation behavior

- Collections use `validationLevel: "strict"` and `validationAction: "error"`.
- `additionalProperties: false` rejects unknown fields, including medical-advice fields.
- Roles are limited to `patient`, `caregiver`, and `doctor`.
- Caregiver links use `active` / `revoked`; revocation records `revoked_at` and `revoked_by`.
- Medication records contain only supplied text (`dosage_text`, `frequency_text`,
  `instructions`). No diagnosis, dosage calculation or recommendation fields exist.
- Cross-collection rules (for example, `patient_user_id` must reference a patient
  account and `caregiver_user_id` must reference a caregiver account) are enforced
  in the service/repository layer in DB-04 and DB-05, because MongoDB validators
  cannot join collections.

## 3. Indexes

| Collection | Index | Type |
| :--- | :--- | :--- |
| `users` | `email` | Unique |
| `users` | `role` | Standard |
| `patients` | `user_id` | Unique |
| `caregiver_links` | `(patient_user_id, caregiver_user_id)` | Unique pair |
| `caregiver_links` | `(caregiver_user_id, status)` | Standard |
| `caregiver_links` | `(patient_user_id, status)` | Standard |
| `medications` | `(patient_user_id, status)` | Standard |
| `medications` | `(patient_user_id, start_date)` | Standard |
| `appointments` | `(patient_user_id, scheduled_at)` | Standard |
| `appointments` | `(patient_user_id, status)` | Standard |
| `care_plans` | `(patient_user_id, status)` | Standard |
| `follow_ups` | `(patient_user_id, status, due_at)` | Standard |
| `follow_ups` | `care_plan_id` | Standard |
| `notifications` | `(user_id, status, scheduled_for)` | Standard |
| `notifications` | `(user_id, created_at)` | Standard |
| `notifications` | `(patient_user_id, type)` | Standard |

The unique e-mail, unique patient profile and unique caregiver-pair indexes
protect the authorization model from duplicate or ambiguous records.

## 4. Authorization boundary

The database layer stores the authorization facts; it does not decide access.
DB-05 and DB-06 must enforce:

- A patient may access only their own records.
- A caregiver may access a patient only while an `active` `caregiver_links`
  record exists for that pair.
- A revoked link denies access on the very next protected request.
- A patient ID supplied by a client is never treated as proof of authorization.

## 5. Verification

Environment used: Windows, Python 3.14.6, pymongo 4.20.2, python-dotenv 1.2.4,
pytest 9.2.0.

| Check | Command | Result |
| :--- | :--- | :--- |
| Schema/index unit tests | `backend/.venv/Scripts/python.exe -m pytest -q` | PASSED (19 tests) |
| Byte-compile | `python -m compileall -q database tests` | PASSED |
| Live MongoDB setup | `python -m database.setup` | NOT RUN — no `mongod`, `mongosh` or Docker on this machine |
| Live connection ping | `python -c "from database import ping_database; ping_database()"` | NOT RUN — no MongoDB server available |
