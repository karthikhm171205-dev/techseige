# CareBridge — Team Task Split

> **Single shared task breakdown** for the four-person CareBridge team.
> All tasks map directly to the approved technology stack (React + Vite, Tailwind CSS, Python + Flask, MongoDB, JWT, Axios) and branch workflow.

---

## Team Overview & Ownership

| Team Member | Primary Role | Owned Paths | Git Branch |
| :--- | :--- | :--- | :--- |
| **HM Karthik** | Frontend & UI | `frontend/` | `feature/frontend` |
| **Karthik** | Backend & REST APIs | `backend/` (API resources & business logic) | `feature/backend` |
| **Vivek** | Database & Authentication | `backend/` (MongoDB models/repos, JWT, RBAC) | `feature/database-auth` |
| **Yashashree** | Care Features & Integration Testing | Reminder/care workflow modules, `tests/` | `feature/care-reminders` |

---

## 1. HM Karthik — Frontend & UI (`feature/frontend`)

- [x] **FE-01: Project Scaffold** — Initialize React + Vite + Tailwind CSS in `frontend/`, configure Axios client, linting, formatting, and `.env.example`.
- [x] **FE-02: App Shell & Routing** — Build responsive layout, navigation bar, protected route guards, and role-based routing (Patient, Caregiver, and Doctor).
- [x] **FE-03: Auth Screens** — Build registration and login forms with client-side validation and error/loading states.
- [x] **FE-04: Role Dashboards** — Build Patient Dashboard, Caregiver Dashboard, and Doctor Direct-Access Dashboard with role-appropriate summaries.
- [x] **FE-05: Patient Profile & Medical History UI** — Build views to view/edit patient profile and medical-history records.
- [x] **FE-06: Caregiver Access & Medical Reports UI** — Build UI for patients to authorize/revoke caregivers, upload medical reports with caregiver visibility controls, and allow doctors direct report access with audit logs.
- [x] **FE-07: Medication Schedule UI** — Build create/read/update/delete views for medication schedules and reminder status indicators.
- [x] **FE-08: Appointment Management UI** — Build views to create, edit, view, and cancel appointments.
- [x] **FE-09: Care-Plan & Follow-Up UI** — Build views for care plans and follow-up task status tracking.
- [x] **FE-10: In-App Notifications UI** — Build notification center displaying upcoming, due, and overdue alerts.
- [x] **FE-11: API Integration & UX Polish** — Connect all views to agreed `/api/*` contracts via Axios; verify loading, empty, success, and error states.
- [x] **FE-12: Accessibility & Build Check** — Verify keyboard navigation, ARIA labels, mobile responsiveness, ESLint (`npm run lint`), and clean production build (`npm run build`).

---

## 2. Karthik — Backend & REST APIs (`feature/backend`)

- [x] **BE-01: Flask App Scaffold** — Set up Flask application factory, blueprints, configuration loader, CORS, and `/api/health` endpoint.
- [x] **BE-02: API Contract & Error Standards** — Finalize `docs/api-contract.md` and implement consistent JSON error handlers and HTTP status codes.
- [x] **BE-03: Patient Profile API** — Implement `/api/patients/*` CRUD endpoints with server-side input validation.
- [x] **BE-04: Medication Schedule API** — Implement `/api/medications/*` CRUD endpoints (no dosage inference or medical advice).
- [x] **BE-05: Appointment API** — Implement `/api/appointments/*` create, read, update, and cancel endpoints.
- [x] **BE-06: Care-Plan & Follow-Up API** — Implement `/api/care-plans/*` endpoints for care plans and follow-up task status updates.
- [x] **BE-07: Notifications API** — Implement `/api/notifications/*` endpoints for the current user's in-app notifications.
- [x] **BE-08: Auth & DB Integration** — Wire Vivek's JWT middleware and MongoDB repositories into all protected endpoints.
- [x] **BE-09: Unit & API Tests** — Write and run unit/API tests covering valid requests, invalid payloads, invalid IDs, and missing resources.

---

## 3. Vivek — Database & Authentication (`feature/database-auth`)

- [x] **DB-01: MongoDB Connection & Schema Design** — Set up MongoDB connection management, collection schemas, validation rules, and indexes.
- [x] **DB-02: Password Hashing & User Auth** — Implement `/api/auth/register`, `/api/auth/login`, and `/api/auth/me` using a maintained password-hashing library.
- [x] **DB-03: JWT Lifecycle** — Implement JWT creation, signature verification, expiry handling, and environment-based secret configuration.
- [x] **DB-04: Role-Based Access Control (RBAC)** — Enforce `patient`, `caregiver`, and `doctor` roles across protected routes.
- [x] **DB-05: Caregiver Authorization & Revocation** — Implement `/api/caregivers/*` for explicit patient-to-caregiver linking (by ID or email) and immediate access revocation, plus direct doctor override access.
- [x] **DB-06: Server-Side Resource Guard** — Enforce strict server-side authorization on every patient-specific resource including medical reports (`caregiver_visible` vs. direct doctor access) and audit logs.
- [x] **DB-07: Security & Auth Tests** — Write and run tests for valid/invalid registration & login, missing/malformed/expired JWTs, linked caregiver access, unlinked caregiver denial, post-revocation denial, and doctor direct report access.

---

## 4. Yashashree — Care Features & Integration Testing (`feature/care-reminders`)

- [x] **QA-01: Reminder Workflow Specification** — Define medication and appointment reminder evaluation rules (upcoming, due, overdue) and explicit time-zone handling. → `docs/reminder-workflow.md`
- [x] **QA-02: Care-Plan & Follow-Up Logic** — Coordinate care-plan and follow-up status transitions with backend and frontend owners. → `backend/care_workflow/follow_ups.py`, `tests/test_follow_ups.py`
- [x] **QA-03: Reminder & Notification Evaluation** — Implement/verify reminder state evaluation and in-app notification generation logic. → `backend/care_workflow/reminders.py`, `tests/test_reminders.py`
- [x] **QA-04: Date & Time-Zone Edge Cases** — Test UTC/local time-zone serialization, upcoming/due/overdue transitions, and boundary timestamps. → `tests/test_timezones.py`
- [x] **QA-05: End-to-End Integration Tests** — Create and run integration tests covering complete Patient, Caregiver, and Doctor user journeys across all workstreams. → `tests/test_integration_flows.py`
- [x] **QA-06: Synthetic Demo Data** — Prepare synthetic test/demo datasets (no real personal or medical data). → `tests/fixtures/synthetic_demo_data.json`
- [x] **QA-07: Bug Tracking & Test Report** — Maintain a factual bug list and verified test report (`PASSED` / `FAILED` / `SKIPPED` / `NOT RUN`). → `docs/test-report.md`

---

## 5. Shared Team Milestones

- [x] **SH-01: Phase 0 Inspection** — Inspect repo state, Git status, and local tool versions.
- [x] **SH-02: Phase 1 Contracts** — Agree on `docs/api-contract.md`, authorization rules, time-zone format, and `.env.example`.
- [x] **SH-03: Phase 2 Scaffold Commit** — Verify clean baseline scaffold before branching.
- [x] **SH-04: Phase 7 Final Integration & Demo Readiness** — Full test suite, production build, security review, and demo walkthrough.