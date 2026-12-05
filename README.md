# CareBridge — Rural & Government Hospital Care Continuity Portal

CareBridge is a full-stack care-continuity companion built primarily for **rural communities, Primary Health Centres (PHCs), Community Health Centres (CHCs), and government hospitals** where patient records are often paper-based, fragmented, or inaccessible across facilities.

- **Live Deployment:** [https://carebridge-chi-six.vercel.app](https://carebridge-chi-six.vercel.app)
- **Repository:** [https://github.com/karthikhm171205-dev/techseige](https://github.com/karthikhm171205-dev/techseige)

> **Healthcare Safety Boundary:** CareBridge is a care-coordination tool only. It does **not** provide medical diagnosis, triage, treatment advice, or dosage recommendations.

---

## Why CareBridge? (Rural & Government Hospital Impact)

Existing public platforms (such as eHospital/ORS, ABDM/ABHA, and eSanjeevani) and urban private EMRs leave critical last-mile gaps in rural regions:

- **Zero-Hardware Paper-to-Digital Capture:** Rural PHCs often lack scanners and HMIS operators. Patients, ASHA/family caregivers, or doctors can snap phone photos of handwritten prescriptions, lab slips, X-rays, and medicine bottles directly into records.
- **Portable Rural Health Card (`CB-XXXXXX`) Without Aadhaar/OTP Lock-In:** Every patient chart receives a short, printable Health Card ID linked to their village/town, district, and nearest PHC/Govt Hospital—usable across facilities without OTP failures.
- **Doctor Direct Clinical Override + Caregiver Privacy:**
  - **Caregivers (family / ASHA):** Require explicit patient approval (`caregiver_links`) and cannot see sensitive reports marked private from caregivers (`caregiver_visible: false`). Revoking access denies subsequent requests immediately.
  - **Doctors (PHC / Govt Hospital):** Receive **direct clinical access** to patient profiles, medications, and **all** medical reports (including reports hidden from caregivers) without waiting for patient approval—searched by name, `CB-XXXXXX`, village, or PHC—with every direct access logged in `access_logs`.
- **9-Language UI + Voice Read-Aloud:** Instant full-app switching across **English, हिन्दी (Hindi), ಕನ್ನಡ (Kannada), தமிழ் (Tamil), తెలుగు (Telugu), മലയാളം (Malayalam), मराठी (Marathi), বাংলা (Bengali), and ગુજરાતી (Gujarati)**, plus one-tap **Listen** (`speechSynthesis`) read-aloud for low-literacy accessibility.
- **Offline Snapshot Mode & 1-Page Printable Referral Summary:** Caches consolidated patient summaries in browser storage for intermittent rural connectivity and prints a 1-page PHC-to-District Hospital referral sheet.
- **CareBridge Hospital Assistant:** Context-aware chatbot answering questions about active medications, overdue reminders, photo uploads, Rural Health Cards, and access permissions while strictly refusing diagnosis or dosage advice.

See [docs/rural-impact-and-differentiation.md](docs/rural-impact-and-differentiation.md) for the full comparison against public systems.

---

## Technology Stack

- **Frontend:** React 19, Vite 6, Tailwind CSS 4, Axios, React Router, Lucide Icons (`frontend/`)
- **Backend:** Python 3.14, Flask, Flask-JWT-Extended, Flask-CORS, Werkzeug (`backend/`)
- **Database:** MongoDB with strict `$jsonSchema` validation & indexes (`backend/database/`)
- **Deployment Config:** Vercel Services (`vercel.json` routing `frontend/` SPA and `backend/app.py` Flask WSGI service)
- **Testing:** `pytest` + `mongomock` (`backend/tests/`), `unittest` (`tests/`)

---

## Key Features & API Route Groups

| Route Group | Purpose |
|---|---|
| `/api/auth/*` | Registration, login, JWT issuance, `/api/auth/me` (`patient`, `caregiver`, `doctor`) |
| `/api/patients/*` | Patient chart CRUD, Rural Health Card (`CB-XXXXXX`), `/directory?q=...` (doctor-only), `/<id>/summary` |
| `/api/caregivers/*` | Explicit patient-to-caregiver approval (by ID or email) and immediate revocation |
| `/api/reports/*` | Medical reports with `caregiver_visible` control, doctor direct override, and `/access-logs?unique=1` |
| `/api/uploads/*` | Multipart photo/PDF upload (`png`, `jpg`, `jpeg`, `webp`, `gif`, `pdf` up to 5 MB) with role-guarded download |
| `/api/medications/*` | Medication schedule CRUD and status updates |
| `/api/appointments/*` | Appointment scheduling, completion, and cancellation |
| `/api/care-plans/*` | Care plans with transition-guarded follow-up tasks |
| `/api/notifications/*` | In-app notifications and `/evaluate` live `upcoming` / `due` / `overdue` reminder check |
| `/api/assistant/chat` | CareBridge Hospital Assistant endpoint with safety guardrails and 9-language support |

---

## Running Locally

### 1. Backend (`http://localhost:5000`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt -r ..\tests\requirements.txt
copy .env.example .env
# Fill in MONGO_URI, SECRET_KEY, and JWT_SECRET_KEY in backend/.env
.\.venv\Scripts\python.exe -m database.setup
.\.venv\Scripts\python.exe app.py
```

### 2. Frontend (`http://localhost:5173`)

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

---

## Deploying to Vercel

This repository uses **Vercel Services** ([vercel.json](vercel.json), [backend/app.py](backend/app.py), and [backend/requirements.txt](backend/requirements.txt)) to build and route the React/Vite frontend (`frontend/`) and Flask API (`backend/`, `/api/*`) together in a single deployment.

Set the following **Environment Variables** in your Vercel project settings (using a cloud **MongoDB Atlas** connection string):

- `MONGO_URI` — MongoDB Atlas URI
- `MONGO_DB_NAME` — `carebridge`
- `SECRET_KEY` — long random string
- `JWT_SECRET_KEY` — long random string
- `JWT_ACCESS_TOKEN_EXPIRES` — `3600`

*(Note: Serverless deployments on Vercel use `/tmp` for ephemeral file storage; for persistent production photo storage across restarts, connect an object store or GridFS.)*

---

## Verification

- **Backend & DB tests (`mongomock`):** `cd backend; .\.venv\Scripts\python.exe -m pytest -q` (80 tests)
- **Care workflow & E2E integration tests:** `backend\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v` (50 tests)
- **Frontend lint & build:** `cd frontend; npm run lint` and `npm run build`
