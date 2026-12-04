# CareBridge

CareBridge is a care-continuity companion for patients, caregivers, and doctors. It centralizes patient profiles, medical reports, medication schedules, appointments, care plans, follow-up tasks, and in-app reminders.

> **Safety notice:** CareBridge is a care-coordination tool only. It does not diagnose, prescribe, recommend dosage changes, or replace healthcare professionals.

## Role & Access Model

- **Patient:** Manages their own profile, medications, appointments, care plans, reports, and explicitly approves or revokes caregivers. Patients may mark individual reports as hidden from caregivers (`caregiver_visible: false`), but cannot hide reports from doctors.
- **Caregiver:** Can access a patient's records **only** while an `active` patient-approved caregiver link exists, and cannot view reports marked hidden from caregivers. Revoking access denies subsequent requests immediately.
- **Doctor:** Has **direct clinical access** to patient profiles, care records, and all medical reports without requiring prior patient permission (including reports restricted from caregivers). Every direct doctor view is recorded in `access_logs` for transparency.

## Tech Stack

- **Frontend:** React, Vite, Tailwind CSS, Axios (`frontend/`)
- **Backend:** Python, Flask, Flask-JWT-Extended, Flask-CORS (`backend/`)
- **Database:** MongoDB (`backend/database/`)
- **Tests:** `pytest` + `mongomock` (`backend/tests/`), `unittest` (`tests/`)

## Running Locally

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt -r ..\tests\requirements.txt
copy .env.example .env
# Set MONGO_URI and JWT_SECRET_KEY in .env, then optionally apply schemas/indexes:
# .\.venv\Scripts\python.exe -m database.setup
.\.venv\Scripts\python.exe app.py
```

### Frontend

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

## Verification

- Backend unit & API suite (`mongomock`): `cd backend; .\.venv\Scripts\python.exe -m pytest -q` (72 tests)
- Care workflow & E2E integration suite: `backend\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v` (50 tests)
- Frontend lint & production build: `cd frontend; npm run lint` and `npm run build`
