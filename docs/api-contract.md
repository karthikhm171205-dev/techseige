# CareBridge API Contract

**Base Path:** `/api`

All API responses use JSON format with consistent error response shapes. Status codes follow HTTP semantics.

---

## API Route Groups

| Route Group | Description |
|---|---|
| `/api/auth/*` | Registration, login and current user |
| `/api/patients/*` | Patient profiles |
| `/api/caregivers/*` | Caregiver relationships and access revocation |
| `/api/medications/*` | Medication schedule records |
| `/api/appointments/*` | Appointments |
| `/api/care-plans/*` | Care plans and follow-up tasks |
| `/api/notifications/*` | Current user's in-app notifications |

---

## Common Response Patterns

### Successful Responses

Most successful endpoints return `200 OK` or `201 Created` with a JSON body containing a `message` field and relevant data.

### Error Responses

All errors return a consistent JSON format:

```json
{
  "error": "<error_type>",
  "message": "<human-readable description>"
}
```

| Error Type | HTTP Status | When to Use |
|---|---|---|
| `bad_request` | 400 | Missing JSON body, invalid/missing required fields |
| `unauthorized` | 401 | Missing or invalid JWT token |
| `forbidden` | 403 | User lacks authorization for the requested resource |
| `not_found` | 404 | Requested resource does not exist |
| `method_not_allowed` | 405 | Request method not allowed for the endpoint |
| `conflict` | 409 | Resource state conflict (e.g., duplicate entry) |
| `internal_error` | 500 | Unexpected server error |

---

## Authentication (`/api/auth/*`)

### POST `/api/auth/register`

Register a new user.

**Request:**
```json
{
  "name": "string",
  "email": "string",
  "password": "string",
  "role": "patient" | "caregiver"
}
```

**Success (201 Created):**
```json
{
  "message": "User registered successfully",
  "user_id": "string",
  "role": "patient"
}
```

**Errors:**
- 400 `bad_request` if required fields are missing
- 409 `conflict` if email already exists

### POST `/api/auth/login`

Login and issue JWT.

**Request:**
```json
{
  "email": "string",
  "password": "string"
}
```

**Success (200 OK):**
```json
{
  "message": "Login successful",
  "token": "string (JWT)"
}
```

**Errors:**
- 401 `unauthorized` if credentials are invalid

### GET `/api/auth/me`

Get current user info (protected).

**Success (200 OK):**
```json
{
  "message": "Current user info",
  "user": {
    "id": "string",
    "name": "string",
    "email": "string",
    "role": "patient" | "caregiver"
  }
}
```

---

## Patients (`/api/patients/*`)

### GET `/api/patients/`

List all patients (protected). Requires appropriate role.

**Query Parameters:**
- `role`: optional filter by role

**Success (200 OK):**
```json
{
  "message": "Patients retrieved",
  "patients": [
    {
      "id": "string",
      "name": "string",
      "email": "string",
      "role": "patient"
    }
  ]
}
```

### POST `/api/patients/`

Create a new patient profile (protected).

**Request:**
```json
{
  "name": "string",
  "email": "string",
  "date_of_birth": "ISO date string",
  "phone": "string (optional)"
}
```

**Success (201 Created):**
```json
{
  "message": "Patient created successfully",
  "patient_id": "string"
}
```

### GET `/api/patients/<patient_id>`

Get a specific patient profile (protected). Server-side authorization enforced.

**Success (200 OK):**
```json
{
  "message": "Patient retrieved",
  "patient": {
    "id": "string",
    "name": "string",
    "email": "string",
    "date_of_birth": "ISO date string",
    "phone": "string (optional)",
    "medical_history": "string (optional)"
  }
}
```

**Errors:**
- 403 `forbidden` if user is not authorized to access this patient
- 404 `not_found` if patient ID does not exist

### PUT `/api/patients/<patient_id>`

Update a patient profile (protected). Server-side authorization enforced.

**Request body:** Same fields as POST /patients (optional fields only)

**Success (200 OK):**
```json
{
  "message": "Patient updated successfully",
  "patient_id": "string"
}
```

**Errors:**
- 400 `bad_request` if validation fails
- 403 `forbidden` if user is not authorized
- 404 `not_found` if patient ID does not exist

---

## Caregivers (`/api/caregivers/*`)

### POST `/api/caregivers/`

Assign a caregiver to a patient (protected). Patient authorizes caregiver.

**Request:**
```json
{
  "caregiver_id": "string",
  "authorization_type": "full" | "limited"
}
```

**Success (201 Created):**
```json
{
  "message": "Caregiver assigned successfully",
  "link_id": "string"
}
```

**Errors:**
- 400 `bad_request` if invalid data
- 403 `forbidden` if user is not the patient
- 404 `not_found` if patient or caregiver not found

### POST `/api/caregivers/revoke`

Revoke caregiver access (protected).

**Request:**
```json
{
  "caregiver_id": "string"
}
```

**Success (200 OK):**
```json
{
  "message": "Caregiver access revoked successfully"
}
```

**Errors:**
- 400 `bad_request` if invalid data
- 403 `forbidden` if user is not the patient
- 404 `not_found` if caregiver-patient link not found

---

## Medications (`/api/medications/*`)

### GET `/api/medications/`

List medications for a patient (protected). Optional `patient_id` query parameter.

### POST `/api/medications/`

Create a new medication schedule (protected).

**Request:**
```json
{
  "patient_id": "string",
  "name": "string",
  "dosage": "string (optional)",
  "frequency": "string",
  "start_date": "ISO date string",
  "time_zone": "string (e.g. 'UTC', 'America/New_York')",
  "reminder_enabled": "boolean"
}
```

**Success (201 Created):**
```json
{
  "message": "Medication created successfully",
  "medication_id": "string"
}
```

**Errors:**
- 400 `bad_request` if required fields are missing

### GET `/api/medications/<medication_id>`

Get a specific medication (protected).

**Success (200 OK):**
```json
{
  "message": "Medication retrieved",
  "medication": { ... }
}
```

### PUT `/api/medications/<medication_id>`

Update a medication (protected).

**Errors:**
- 400 `bad_request` if validation fails
- 403 `forbidden` if not authorized
- 404 `not_found` if medication not found

### DELETE `/api/medications/<medication_id>`

Delete a medication (protected).

---

## Appointments (`/api/appointments/*`)

### GET `/api/appointments/`

List appointments for a patient (protected). Optional `patient_id` query parameter.

### POST `/api/appointments/`

Create a new appointment (protected).

**Request:**
```json
{
  "patient_id": "string",
  "title": "string",
  "description": "string (optional)",
  "start_time": "ISO datetime string",
  "end_time": "ISO datetime string (optional)",
  "time_zone": "string (e.g. 'UTC', 'America/New_York')"
}
```

**Success (201 Created):**
```json
{
  "message": "Appointment created successfully",
  "appointment_id": "string"
}
```

### GET `/api/appointments/<appointment_id>`

Get a specific appointment (protected).

### PUT `/api/appointments/<appointment_id>`

Update an appointment (protected). Can be used to cancel an appointment.

### DELETE `/api/appointments/<appointment_id>`

Cancel an appointment (protected).

---

## Care-Plans (`/api/care-plans/*`)

### GET `/api/care-plans/`

List care plans for a patient (protected). Optional `patient_id` query parameter.

### POST `/api/care-plans/`

Create a new care plan (protected).

**Request:**
```json
{
  "patient_id": "string",
  "title": "string",
  "description": "string (optional)",
  "follow_up_tasks": [
    {
      "description": "string",
      "due_date": "ISO date string",
      "completed": "boolean"
    }
  ]
}
```

**Success (201 Created):**
```json
{
  "message": "Care plan created successfully",
  "care_plan_id": "string"
}
```

### GET `/api/care-plans/<care_plan_id>`

Get a specific care plan (protected).

### PUT `/api/care-plans/<care_plan_id>`

Update a care plan (protected). Updates follow-up task statuses.

---

## Notifications (`/api/notifications/*`)

### GET `/api/notifications/`

List the current user's in-app notifications (protected). JWT required.

**Success (200 OK):**
```json
{
  "message": "Notifications retrieved",
  "notifications": [
    {
      "id": "string",
      "type": "upcoming" | "due" | "overdue",
      "message": "string",
      "due_date": "ISO datetime string (optional)",
      "read": "boolean"
    }
  ]
}
```

### POST `/api/notifications/`

Create a new notification (protected).

**Request:**
```json
{
  "type": "upcoming" | "due" | "overdue",
  "message": "string",
  "due_date": "ISO datetime string (optional)"
}
```

**Success (201 Created):**
```json
{
  "message": "Notification created successfully",
  "notification_id": "string"
}
```

---

## Time & Date Handling

- All date/time values are stored as ISO 8601 strings with an explicit time zone.
- Time zone format: IANA time zone names (e.g., `UTC`, `America/New_York`) or `UTC`.
- Server interprets all date/times in the context of the patient's or user's assigned time zone.
- Reminder states:
  - **Upcoming:** Scheduled time is in the future
  - **Due:** Scheduled time is within the current window
  - **Overdue:** Scheduled time has passed

---

## Authorization Rules

- **Patients** can access their own records only.
- **Caregivers** can access only patients who have explicitly authorized them via `/api/caregivers/*`.
- **All patient-specific requests** are enforced server-side. The patient ID from the URL must match an authorized relationship.
- Revoked caregiver access is immediately denied on subsequent protected requests.

---

## Synthetic Data Note

- All development, tests, screenshots, and demos must use synthetic patient records.
- No real personal or medical data should be used.