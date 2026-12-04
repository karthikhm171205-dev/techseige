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

- [ ] **FE-01: Project Scaffold** — Initialize React + Vite + Tailwind CSS in `frontend/`, configure Axios client, linting, formatting, and `.env.example`.
- [ ] **FE-02: App Shell & Routing** — Build responsive layout, navigation bar, protected route guards, and role-based routing (Patient vs. Caregiver).
- [ ] **FE-03: Auth Screens** — Build registration and login forms with client-side validation and error/loading states.
- [ ] **FE-04: Role Dashboards** — Build Patient Dashboard and Caregiver Dashboard with role-appropriate summaries.
- [ ] **FE-05: Patient Profile & Medical History UI** — Build views to view/edit patient profile and medical-history records.
- [ ] **FE-06: Caregiver Access Management UI** — Build UI for patients to authorize caregivers and revoke caregiver access.
- [ ] **FE-07: Medication Schedule UI** — Build create/read/update/delete views for medication schedules and reminder status indicators.
- [ ] **FE-08: Appointment Management UI** — Build views to create, edit, view, and cancel appointments.
- [ ] **FE-09: Care-Plan & Follow-Up UI** — Build views for care plans and follow-up task status tracking.
- [ ] **FE-10: In-App Notifications UI** — Build notification center displaying upcoming, due, and overdue alerts.
- [ ] **FE-11: API Integration & UX Polish** — Connect all views to agreed `/api/*` contracts via Axios; verify loading, empty, success, and error states.
- [ ] **FE-12: Accessibility & Build Check** — Verify keyboard navigation, ARIA labels, mobile responsiveness, and clean production build (`npm run build`).

---

## 2. Karthik — Backend & REST APIs (`feature/backend`)

- [ ] **BE-01: Flask App Scaffold** — Set up Flask application factory, blueprints, configuration loader, CORS, and `/api/health` endpoint.
- [ ] **BE-02: API Contract & Error Standards** — Finalize `docs/api-contract.md` and implement consistent JSON error handlers and HTTP status codes.
- [ ] **BE-03: Patient Profile API** — Implement `/api/patients/*` CRUD endpoints with server-side input validation.
- [ ] **BE-04: Medication Schedule API** — Implement `/api/medications/*` CRUD endpoints (no dosage inference or medical advice).
- [ ] **BE-05: Appointment API** — Implement `/api/appointments/*` create, read, update, and cancel endpoints.
- [ ] **BE-06: Care-Plan & Follow-Up API** — Implement `/api/care-plans/*` endpoints for care plans and follow-up task status updates.
- [ ] **BE-07: Notifications API** — Implement `/api/notifications/*` endpoints for the current user's in-app notifications.
- [ ] **BE-08: Auth & DB Integration** — Wire Vivek's JWT middleware and MongoDB repositories into all protected endpoints.
- [ ] **BE-09: Unit & API Tests** — Write and run unit/API tests covering valid requests, invalid payloads, invalid IDs, and missing resources.

---

## 3. Vivek — Database & Authentication (`feature/database-auth`)

- [ ] **DB-01: MongoDB Connection & Schema Design** — Set up MongoDB connection management, collection schemas, validation rules, and indexes.
- [ ] **DB-02: Password Hashing & User Auth** — Implement `/api/auth/register`, `/api/auth/login`, and `/api/auth/me` using a maintained password-hashing library.
- [ ] **DB-03: JWT Lifecycle** — Implement JWT creation, signature verification, expiry handling, and environment-based secret configuration.
- [ ] **DB-04: Role-Based Access Control (RBAC)** — Enforce `patient` and `caregiver` roles across protected routes.
- [ ] **DB-05: Caregiver Authorization & Revocation** — Implement `/api/caregivers/*` for explicit patient-to-caregiver linking and immediate access revocation.
- [ ] **DB-06: Server-Side Resource Guard** — Enforce strict server-side authorization on every patient-specific resource (never trust patient ID alone).
- [ ] **DB-07: Security & Auth Tests** — Write and run tests for valid/invalid registration & login, missing/malformed/expired JWTs, linked caregiver access, unlinked caregiver denial, and post-revocation denial.

---

## 4. Yashashree — Care Features & Integration Testing (`feature/care-reminders`)

- [x] **QA-01: Reminder Workflow Specification** — Define medication and appointment reminder evaluation rules (upcoming, due, overdue) and explicit time-zone handling. → `docs/reminder-workflow.md`
- [x] **QA-02: Care-Plan & Follow-Up Logic** — Coordinate care-plan and follow-up status transitions with backend and frontend owners. → `backend/care_workflow/follow_ups.py`, `tests/test_follow_ups.py`
- [x] **QA-03: Reminder & Notification Evaluation** — Implement/verify reminder state evaluation and in-app notification generation logic. → `backend/care_workflow/reminders.py`, `tests/test_reminders.py`
- [x] **QA-04: Date & Time-Zone Edge Cases** — Test UTC/local time-zone serialization, upcoming/due/overdue transitions, and boundary timestamps. → `tests/test_timezones.py`
- [ ] **QA-05: End-to-End Integration Tests** — Create and run integration tests covering complete Patient and Caregiver user journeys across all four workstreams. **Partial:** workflow pipeline PASSED; full journey gated by `CAREBRIDGE_E2E=1` because auth/REST/DB are still stubs (B-02).
- [x] **QA-06: Synthetic Demo Data** — Prepare synthetic test/demo datasets (no real personal or medical data). → `tests/fixtures/synthetic_demo_data.json`
- [x] **QA-07: Bug Tracking & Test Report** — Maintain a factual bug list and verified test report (`PASSED` / `FAILED` / `SKIPPED` / `NOT RUN`). → `docs/test-report.md`

---

## 5. Shared Team Milestones

- [ ] **SH-01: Phase 0 Inspection** — Inspect repo state, Git status, and local tool versions.
- [ ] **SH-02: Phase 1 Contracts** — Agree on `docs/api-contract.md`, authorization rules, time-zone format, and `.env.example`.
- [ ] **SH-03: Phase 2 Scaffold Commit** — Verify clean baseline scaffold before branching.
- [ ] **SH-04: Phase 7 Final Integration & Demo Readiness** — Full test suite, production build, security review, and demo walkthrough.