# CareBridge API Contract

**Base Path:** `/api`

All responses are JSON. Protected endpoints require:

```
Authorization: Bearer <JWT access token>
```

`patient_id` is the patient's **user id** (`users._id`, stored as
`patients.user_id` and `patient_user_id` on every patient-scoped record).

---

## Error Responses

All errors use the same shape:

```json
{ "error": "<error_type>", "message": "<human-readable description>" }
```

| Error Type | HTTP Status | When |
|---|---|---|
| `bad_request` | 400 | Missing/invalid JSON body or fields |
| `unauthorized` | 401 | Missing, invalid or expired JWT |
| `forbidden` | 403 | Authenticated but not allowed to access the resource |
| `not_found` | 404 | Resource or route does not exist |
| `method_not_allowed` | 405 | Method not supported by the route |
| `conflict` | 409 | Duplicate account or invalid state transition |
| `internal_error` | 500 | Unexpected server error |

---

## Authentication (`/api/auth/*`)

### POST `/api/auth/register`

```json
{ "name": "string", "email": "string", "password": "string", "role": "patient" | "caregiver" | "doctor" }
```

- `password` must be at least 8 characters.
- `201 Created`: `{ "message": "...", "user_id": "string", "role": "patient" | "caregiver" | "doctor" }`
- `400 bad_request` for missing/invalid fields.
- `409 conflict` when the e-mail already exists.

### POST `/api/auth/login`

```json
{ "email": "string", "password": "string" }
```

- `200 OK`: `{ "message": "...", "token": "<JWT>", "user_id": "string", "role": "..." }`
- `401 unauthorized` for invalid credentials or an inactive account.

### GET `/api/auth/me` (protected)

- `200 OK`: `{ "message": "...", "user": { "id", "full_name", "email", "role", "is_active" } }`

---

## Patients (`/api/patients/*`)

### GET `/api/patients` (protected)

Returns the profiles the caller may access: their own profile (patient), the
profiles of actively linked patients (caregiver), or all patient profiles
directly without prior permission (doctor).

Optional query: `?patient_id=<id>`.

```json
{ "message": "Patients retrieved", "patients": [ { "patient_id": "...", "full_name": "...", "date_of_birth": "YYYY-MM-DD", "...": "..." } ], "count": 1 }
```

### GET `/api/patients/directory` (protected, doctor only)

Returns all active patient accounts (enriched with `health_card_id`, `village_town`,
`district`, `phc_name`, `preferred_language`, and profile summary if created) for
direct clinical lookup without prior patient approval. Supports `?q=<search>` across
name, email, Health Card ID (`CB-...`), village, district, or PHC. `403` for non-doctors.

### GET `/api/patients/<patient_id>/summary` (protected)

Returns a consolidated 1-page continuity summary (`patient`, `medications`,
`appointments`, `care_plans`, `reports`) for printable rural/PHC referrals and
offline caching. Respects `caregiver_visible` for caregivers and grants direct
access (with `access_logs` entry) to doctors.

### POST `/api/patients` (protected, patient only)

```json
{
  "full_name": "string",
  "date_of_birth": "YYYY-MM-DD",
  "gender": "female | male | other | prefer_not_to_say",
  "phone": "string",
  "address": { "line1": "...", "city": "...", "country": "..." },
  "blood_group": "A+ | A- | B+ | B- | AB+ | AB- | O+ | O- | unknown",
  "emergency_contact": { "name": "...", "relationship": "...", "phone": "..." },
  "medical_history": [ { "condition": "...", "diagnosed_on": "YYYY-MM-DD", "notes": "..." } ],
  "allergies": [ "string" ]
}
```

- `full_name` and `date_of_birth` are required; the rest are optional.
- `201 Created`: `{ "message": "...", "patient_id": "...", "profile_id": "..." }`
- `409 conflict` when the account already has a profile.

### GET `/api/patients/<patient_id>` (protected)

- `200 OK`: `{ "message": "...", "patient": { ... } }`
- `403 forbidden` when the caller is not the patient or an active caregiver.
- `404 not_found` for an unknown id.

### PUT `/api/patients/<patient_id>` (protected)

Same fields as POST, all optional. `400` on invalid values, `403` when
unauthorized, `404` when missing.

---

## Caregivers (`/api/caregivers/*`)

### GET `/api/caregivers?patient_id=<id>` (protected)

Lists active caregivers for a patient the caller may access.

```json
{ "message": "Caregivers retrieved", "caregivers": [ { "link_id": "...", "caregiver_id": "...", "full_name": "...", "email": "..." } ], "count": 1 }
```

### POST `/api/caregivers` (protected, patient only)

```json
{ "caregiver_id": "string" }
```
(or `{ "caregiver_email": "string" }`)

Creates or reactivates the link. `201 Created` with `{ "message": "...", "link_id": "...", "patient_id": "...", "caregiver_id": "..." }`.
`403` when the caller is not a patient; `404` when the caregiver account does not exist.

### POST `/api/caregivers/revoke` (protected, patient only)

```json
{ "caregiver_id": "string" }
```
(or `{ "caregiver_email": "string" }`)

Immediately denies the caregiver on subsequent requests. `404` when no active link exists.

---

## Medical Reports (`/api/reports/*`)

### GET `/api/reports?patient_id=<id>` (protected)

- **Patient:** returns all of their own reports.
- **Caregiver:** returns reports only for actively linked patients where `caregiver_visible` is `true`.
- **Doctor:** has direct clinical access to **all** patient reports without prior patient permission (including reports where `caregiver_visible` is `false`), and records an audit entry in `access_logs`.

### POST `/api/reports` (protected)

```json
{
  "patient_id": "string (defaults to self for patients)",
  "title": "string",
  "report_type": "lab | imaging | clinical_note | discharge_summary | vitals | other",
  "summary": "string",
  "findings": "string (optional)",
  "clinician_name": "string (optional)",
  "facility": "string (optional)",
  "recorded_at": "ISO 8601 date-time (default now)",
  "timezone": "IANA name (default UTC)",
  "caregiver_visible": true,
  "notes": "string (optional)"
}
```

`hide_from_caregivers` (boolean) is accepted as an inverse alias for `caregiver_visible`.

### GET / PUT / DELETE `/api/reports/<report_id>` (protected)

- `GET`: returns `{ "report": { ... } }`; `403` if an active caregiver attempts to view a report marked `caregiver_visible: false`. Doctors always have direct access.
- `PUT`: partial update; only the patient or a doctor may change `caregiver_visible`.
- `DELETE`: allowed for the patient or a doctor (`403` for caregivers).

### GET `/api/reports/access-logs?patient_id=<id>` (protected, patient or doctor)

Returns audit entries showing direct doctor accesses (`direct_doctor_override`) and access history. `403` for caregivers.

---

## Photo & Document Uploads (`/api/uploads/*`)

### POST `/api/uploads` (protected, `multipart/form-data`)

Accepts `file` (`png`, `jpg`, `jpeg`, `webp`, `gif`, `pdf`, max 5 MB), optional `patient_id` (defaults to self for patients), and optional `category` (`report | medication | profile | appointment | care_plan | other`).

- `201 Created`: `{ "message": "...", "attachment": { "file_id", "filename", "content_type", "size_bytes", "url", "uploaded_at" } }`

### GET `/api/uploads/<upload_id>` (protected)

Serves the uploaded image/PDF when the caller is authorized for the patient. Caregivers are denied (`403`) if the file belongs exclusively to a report with `caregiver_visible: false`.

---

## CareBridge Assistant Chatbot (`/api/assistant/*`)

### POST `/api/assistant/chat` (protected)

```json
{ "message": "string", "patient_id": "string (optional)" }
```

Answers care-coordination questions using only the caller's authorized records and returns navigation actions (`{ "reply", "actions", "suggestions", "safety_note" }`). Does not diagnose, triage emergencies, or recommend dosage changes.

---

## Medications (`/api/medications/*`)

### GET `/api/medications?patient_id=<id>` (protected)

```json
{ "message": "Medications retrieved", "medications": [ ... ], "count": 1 }
```

### POST `/api/medications` (protected)

```json
{
  "patient_id": "string",
  "name": "string",
  "dosage_text": "string",
  "frequency_text": "string (optional)",
  "schedule_times": [ "HH:MM" ],
  "start_date": "YYYY-MM-DD (defaults to today)",
  "end_date": "YYYY-MM-DD (optional)",
  "timezone": "IANA name (default UTC)",
  "instructions": "string (optional)",
  "status": "active | stopped (default active)"
}
```

Aliases accepted: `dosage` for `dosage_text`, `frequency` for `frequency_text`,
`time_of_day` for a single-element `schedule_times`, `time_zone` for `timezone`.

- `201 Created`: `{ "message": "...", "medication_id": "..." }`
- `400 bad_request` for unknown fields or invalid times/dates/time zones.
- `403 forbidden` for an unauthorized `patient_id`.

### GET / PUT / DELETE `/api/medications/<medication_id>` (protected)

- GET: `200` with `{ "medication": { ... } }`.
- PUT: partial update of the fields above except `patient_id`; `200` on success.
- DELETE: removes the record; `200` on success.
- `403` when unauthorized, `404` when missing or the id is malformed.

No dosage inference or medical advice is performed by the API.

---

## Appointments (`/api/appointments/*`)

### GET `/api/appointments?patient_id=<id>` (protected)

```json
{ "message": "Appointments retrieved", "appointments": [ ... ], "count": 1 }
```

### POST `/api/appointments` (protected)

```json
{
  "patient_id": "string",
  "title": "string",
  "scheduled_at": "ISO 8601 date-time",
  "timezone": "IANA name (default UTC)",
  "duration_minutes": 30,
  "clinician_name": "string (optional)",
  "location": "string (optional)",
  "notes": "string (optional)",
  "status": "scheduled | completed | cancelled (default scheduled)"
}
```

`start_time` is accepted as an alias for `scheduled_at`.

- `201 Created`: `{ "message": "...", "appointment_id": "..." }`

### GET / PUT / DELETE `/api/appointments/<appointment_id>` (protected)

- PUT updates fields or sets `status`; setting `cancelled` stamps `cancelled_at`.
- DELETE cancels the appointment (keeps the record with `status: "cancelled"`).

---

## Care Plans (`/api/care-plans/*`)

### GET `/api/care-plans?patient_id=<id>` (protected)

```json
{ "message": "Care plans retrieved", "care_plans": [ ... ], "count": 1 }
```

### POST `/api/care-plans` (protected)

```json
{
  "patient_id": "string",
  "title": "string",
  "description": "string (optional)",
  "status": "active | completed | archived (default active)",
  "follow_up_tasks": [
    {
      "title": "string",
      "due_at": "ISO 8601 date-time",
      "timezone": "IANA name (default UTC)",
      "notes": "string (optional)"
    }
  ]
}
```

`description` is accepted as an alias for a follow-up `title`, and `due_date`
for `due_at`.

- `201 Created`: `{ "message": "...", "care_plan_id": "...", "follow_up_ids": [ "..." ] }`

### GET `/api/care-plans/<care_plan_id>` (protected)

```json
{ "message": "Care plan retrieved", "care_plan": { ... }, "follow_ups": [ ... ] }
```

### PUT `/api/care-plans/<care_plan_id>` (protected)

Updates `title`, `description`, `status`, and/or follow-up statuses:

```json
{
  "status": "active | completed | archived",
  "follow_up_tasks": [ { "id": "string", "status": "pending | completed | cancelled" } ]
}
```

Follow-up transitions are validated (`pending -> completed|cancelled`,
`completed|cancelled -> pending`). A care plan can only move to `completed`
when every follow-up is `completed` or `cancelled`; otherwise `409 conflict`.

---

## Notifications (`/api/notifications/*`)

`type` is the notification category from the database schema:
`medication`, `appointment`, `care_plan`, or `follow_up`.
`status` is `pending`, `read`, or `dismissed`.

### GET `/api/notifications` (protected)

Returns the caller's own notifications. Optional query filters:
`?status=...`, `?type=...`, `?patient_id=...`.

```json
{
  "message": "Notifications retrieved",
  "notifications": [
    {
      "id": "string",
      "type": "medication",
      "title": "string",
      "message": "string",
      "related_id": "string",
      "scheduled_for": "ISO 8601 date-time",
      "timezone": "UTC",
      "status": "pending",
      "read": false
    }
  ],
  "count": 1
}
```

### POST `/api/notifications` (protected)

```json
{
  "type": "medication | appointment | care_plan | follow_up",
  "title": "string",
  "message": "string",
  "patient_id": "string (required for caregivers, defaults to self for patients)",
  "scheduled_for": "ISO 8601 date-time (default now)",
  "timezone": "IANA name (default UTC)",
  "related_id": "string (optional)"
}
```

- `201 Created`: `{ "message": "...", "notification_id": "..." }`

### GET / PUT / DELETE `/api/notifications/<notification_id>` (protected)

- GET: returns the notification; `403` when it belongs to another user.
- PUT: accepts `read` (boolean), `status`, `title`, `message`, `scheduled_for`,
  `timezone`; marking read stamps `read_at`.
- DELETE: soft-dismisses the notification (`status: "dismissed"`).

### POST `/api/notifications/evaluate` (protected)

Evaluates live `upcoming`, `due`, and `overdue` reminders from saved
medications, appointments, and follow-ups using `care_workflow.reminders`.
Accepts optional `{ "patient_id": "...", "now": "ISO 8601" }`.

---

## Time & Date Handling

- Instants are stored as timezone-aware UTC and serialized as ISO 8601 with `Z`.
- Calendar-only values (for example `date_of_birth`, `start_date`) use `YYYY-MM-DD`.
- Every scheduled record carries an IANA time-zone name; `schedule_times` use `HH:MM`.
- Reminder states (`upcoming`, `due`, `overdue`) are derived by the care-workflow
  module; they are not stored as the notification `type`.

---

## Authorization Rules

- A **patient** can access only their own records and manage caregiver links and caregiver report visibility.
- A **caregiver** can access only patients with an `active` caregiver link, and cannot view reports marked `caregiver_visible: false`.
- A **doctor** has direct clinical access to patient profiles, care records, and all medical reports without requiring prior patient permission (even when `caregiver_visible` is `false`), and direct doctor reads are recorded in `access_logs`.
- Authorization is enforced server-side on every patient-scoped request; a
  supplied `patient_id` is never trusted on its own.
- Revoked caregiver links are denied immediately.

---

## Synthetic Data Note

All development, tests, screenshots and demos must use synthetic records. No
real personal or medical data may be used.
