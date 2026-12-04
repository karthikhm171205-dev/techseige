# CAREBRIDGE — MASTER TASK FILE FOR OPENCODE

> This is the single shared project task file for the entire four-person team.
> Do not create separate task files or separate instructions for each member.
> Use this file together with `AGENTS.md`, `implementation.md`, and the documents in `docs/`.

---

## 1. YOUR ROLE

Act as the technical implementation assistant for **CareBridge**, a hackathon project.

Your job is to help the team plan, scaffold, implement, test, integrate, document, and prepare the project for demonstration. Work systematically and verify every command and result. Do not claim that code, tests, commits, branches, integrations, or deployments exist unless you have actually verified them.

The team uses **OpenCode and Antigravity**. Both tools must follow the same repository instructions and ownership boundaries.

Do not add the AI assistant as an author, contributor, maintainer, team member, or Git identity.

## 2. PROJECT DEFINITION

**Project name:** CareBridge  
**Problem statement:** Care-continuity companion for patients and caregivers.

### Problem

Patients and caregivers may struggle to coordinate routine care because patient information, medication schedules, appointments, care instructions, and follow-up tasks are spread across different places.

### Objective

Build a centralized application that helps patients and their authorized caregivers organize patient information and everyday care activities.

### Planned features

1. Patient and caregiver registration/login.
2. Patient profile and medical-history records.
3. Explicit patient-to-caregiver authorization and access revocation.
4. Medication schedule records and reminders.
5. Appointment management and reminders.
6. Care-plan and follow-up tracking.
7. In-app notifications for upcoming or overdue activities.
8. Role-appropriate patient and caregiver dashboards.

These are coordination features. The application must not diagnose, prescribe, recommend dosage changes, or replace healthcare professionals.

## 3. APPROVED TECHNOLOGY STACK

Use this stack unless the user explicitly approves a change:

- Frontend: React + Vite
- Styling: Tailwind CSS
- Backend: Python + Flask
- Database: MongoDB
- Authentication: JWT
- Frontend API client: Axios
- Version control: Git + GitHub
- AI development tools: OpenCode + Antigravity

Do not silently substitute technologies. Do not invent package versions or tool configuration. Inspect the installed environment and use currently supported package versions. Record selected versions in project documentation.

## 4. TEAM AND SINGLE SHARED TASK ALLOCATION

All work belongs to one project and one shared repository. Do not generate four separate task files.

| Team member | Primary responsibility | Ownership |
|---|---|---|
| HM Karthik | Frontend and UI | `frontend/` |
| Karthik | Backend and REST APIs | Flask API resources and business logic in `backend/` |
| Vivek | Database and authentication | MongoDB models/repositories, JWT, roles and authorization |
| Yashashree | Care features and integration testing | Reminder/care workflow modules, integration tests and test records |

### HM Karthik — Frontend and UI

- Set up React/Vite frontend.
- Build application shell, routing, navigation and responsive layout.
- Build registration/login screens and patient/caregiver dashboards.
- Build patient profile, medication, appointment, care-plan, follow-up and notification views.
- Integrate APIs using Axios after API contracts are agreed.
- Include loading, empty, success and error states.
- Ensure accessible labels, keyboard usability and mobile responsiveness.

### Karthik — Backend and REST APIs

- Set up Flask application structure and configuration.
- Implement REST resources for patient profiles, medications, appointments, care plans, follow-ups and notifications.
- Add server-side validation, consistent errors and suitable HTTP status codes.
- Coordinate authentication middleware and data access with Vivek.
- Document API endpoints and request/response formats.
- Add unit and API tests for owned endpoints.

### Vivek — Database and authentication

- Design MongoDB collections, validation rules and indexes.
- Implement registration/login and secure password hashing.
- Implement JWT creation, verification and expiry handling.
- Implement patient/caregiver roles and explicit caregiver authorization.
- Implement access revocation.
- Enforce authorization on the server for every protected patient resource.
- Add tests for allowed and denied access.

### Yashashree — Care features and integration testing

- Define medication and appointment reminder workflows.
- Coordinate implementation of care-plan and follow-up tracking.
- Coordinate notification behavior with backend and frontend owners.
- Verify due, upcoming and overdue states, including date/time-zone handling.
- Create and run integration tests for patient and caregiver journeys.
- Maintain a factual bug list and test report.

### Shared ownership rules

- Each person leads their assigned area.
- Do not modify another member's owned files without coordinating with that owner.
- Shared interfaces, API schemas, configuration and shared components must be agreed before implementation.
- Any member may review another member's code.
- Every member must update their own contribution log as work happens.
- Do not fabricate names, contributions, commits, tests or outcomes.

## 5. REPOSITORY STRUCTURE

Use this structure as the intended target. Inspect the existing repository first and preserve useful existing files.

```text
CareBridge/
├── AGENTS.md
├── task.md
├── implementation.md
├── README.md
├── frontend/
├── backend/
├── tests/
└── docs/
    ├── architecture.md
    ├── requirements.md
    ├── api-contract.md
    ├── development-workflow.md
    ├── task-split.md
    └── contributions/
        ├── HM-Karthik.md
        ├── Karthik.md
        ├── Vivek.md
        └── Yashashree.md
```

If a file already exists, inspect and update it carefully rather than overwriting it blindly.

## 6. REQUIRED EXECUTION ORDER

Follow these phases in order. Do not skip validation or documentation.

### PHASE 0 — Inspect and report

Before changing anything:

1. Print the current working directory.
2. Inspect the repository files and folders.
3. Check whether Git is initialized.
4. Check current branch, working-tree status and recent commits.
5. Inspect existing `AGENTS.md`, `README.md`, `implementation.md` and `docs/`.
6. Check installed Python, Node.js, npm and Git versions.
7. Check whether a MongoDB connection choice or environment configuration already exists.
8. Identify existing user changes and do not overwrite them.

Report what exists, what is missing, and any risks. Do not assume a clean repository.

### PHASE 1 — Confirm project contracts

Before parallel feature implementation:

1. Review the approved stack and team assignments.
2. Review `docs/requirements.md` and `docs/architecture.md`.
3. Finalize API request/response schemas in `docs/api-contract.md`.
4. Finalize the authorization rules for patient/caregiver access.
5. Agree date/time serialization and time-zone behavior.
6. Agree environment variable names and `.env.example` contents.
7. Identify which shared files each workstream may edit.

If a critical decision is missing, ask the user one focused question rather than inventing a requirement.

### PHASE 2 — Scaffold the repository

After inspection and contract review:

1. Initialize Git only if it is not already initialized.
2. Create or complete the agreed directory structure.
3. Scaffold React + Vite in `frontend/`.
4. Scaffold Flask in `backend/`.
5. Add minimal health-check functionality.
6. Add environment-variable examples containing placeholders only.
7. Add appropriate `.gitignore` files.
8. Add dependency manifests and setup instructions.
9. Add linting, formatting and test configuration where appropriate.
10. Keep dependencies minimal and explain significant additions.
11. Run scaffold validation, frontend build and backend checks.
12. Record actual test results.

If the repository is already initialized, do not reinitialize it. If there are uncommitted changes, preserve them and do not include them in a commit unintentionally.

### PHASE 3 — Git branches

Use these work branches:

- `feature/frontend` — HM Karthik
- `feature/backend` — Karthik
- `feature/database-auth` — Vivek
- `feature/care-reminders` — Yashashree

Rules:

1. Check branch and working-tree status before creating or switching branches.
2. Create branches from the agreed stable scaffold commit.
3. Do not develop directly on `main` after the scaffold commit.
4. Keep work isolated and commits focused.
5. Never discard, stash, reset, rebase, amend, force-push or overwrite user work without explicit authorization.
6. Do not push to a remote or merge branches without explicit user authorization.
7. If branch creation would disturb existing work, stop and explain the issue first.

### PHASE 4 — Implement core platform

Implement in dependency order:

1. Database connection and data model interfaces.
2. Registration, login, JWT and current-user endpoint.
3. Patient and caregiver roles.
4. Patient profile endpoints and UI.
5. Patient-to-caregiver authorization and revocation.
6. Medication schedule records.
7. Appointment records.
8. Care plans and follow-up tasks.
9. Reminder evaluation and in-app notifications.
10. Patient and caregiver dashboards.
11. End-to-end integration.

Respect the ownership boundaries in Section 4. Coordinate before changing files owned by another workstream.

### PHASE 5 — Testing and security

Testing is mandatory. Run relevant checks after each meaningful task.

Test at least:

- Registration with valid and invalid data.
- Login with valid and invalid credentials.
- Missing, malformed and expired JWT.
- Patient access to their own records.
- Caregiver access to an explicitly linked patient.
- Caregiver denial for an unlinked patient.
- Caregiver denial after access is revoked.
- Invalid IDs and missing resources.
- Medication schedule create/read/update/delete behavior.
- Appointment create/read/update/cancel behavior.
- Care-plan and follow-up status behavior.
- Upcoming and overdue reminder behavior.
- Date/time-zone edge cases.
- Frontend loading, empty, error and success states.
- Responsive layout and production build.
- Integration across all four workstreams.

For each test, label the result **PASSED**, **FAILED**, **SKIPPED**, or **NOT RUN**. Include the actual command and a concise result. Never report a test as passed unless it ran successfully.

### PHASE 6 — Documentation and handoff

Keep these files accurate:

- `README.md`
- `AGENTS.md`
- `implementation.md`
- `docs/architecture.md`
- `docs/requirements.md`
- `docs/api-contract.md`
- `docs/development-workflow.md`
- `docs/task-split.md`
- `docs/contributions/HM-Karthik.md`
- `docs/contributions/Karthik.md`
- `docs/contributions/Vivek.md`
- `docs/contributions/Yashashree.md`

Each contribution log must record only verified work:

- Date
- Work undertaken
- Features/modules implemented
- Files changed
- Branch and commit hash, if any
- Technical decisions and challenges
- Tests run and actual outcomes
- Shared work clearly separated from individual work

### PHASE 7 — Final integration and demo readiness

Only after all workstreams are complete:

1. Review all branches and pull requests.
2. Check for conflicts and interface mismatches.
3. Run the full test suite.
4. Run frontend production build and backend checks.
5. Review authorization and data exposure risks.
6. Confirm that demo data is synthetic.
7. Document known limitations and untested areas.
8. Prepare a short end-to-end demo walkthrough.
9. Ask for explicit authorization before merging to `main` or deploying.

Do not generate final individual contribution PDFs until the user/team explicitly sends the exact command:

**`Project is Finished`**

If that command is received before implementation, integration and testing are complete, report outstanding work instead of generating completion reports.

## 7. API ROUTE GROUPS — DRAFT

Use `/api` as the base prefix. Final schemas and permissions must be agreed and recorded in `docs/api-contract.md` before implementation.

- `/api/auth/*` — registration, login and current user.
- `/api/patients/*` — patient profiles.
- `/api/caregivers/*` — caregiver relationships and access revocation.
- `/api/medications/*` — medication schedule records.
- `/api/appointments/*` — appointments.
- `/api/care-plans/*` — care plans and follow-up tasks.
- `/api/notifications/*` — current user's in-app notifications.

Do not assume that these routes already exist. Do not return patient data solely because the caller knows a patient ID.

## 8. SECURITY, PRIVACY AND HEALTHCARE SAFETY

Mandatory:

- Hash passwords using a maintained password-hashing library.
- Keep JWT signing keys, database credentials and other secrets in environment variables.
- Commit `.env.example` placeholders, never real `.env` files or credentials.
- Enforce authorization server-side on every patient-specific request.
- Caregivers may access only patients who have explicitly authorized them.
- Revoked caregiver access must be denied on subsequent protected requests.
- Use synthetic patient records for development, tests, screenshots and demos.
- Minimize the amount of personal and medical information collected.
- Do not log passwords, tokens, or sensitive patient details.
- Do not implement diagnosis, triage, treatment advice or medication dosage recommendations.
- Do not claim that reminders are guaranteed to be delivered or prove that medication was taken.
- Do not claim regulatory compliance without a formal review.

## 9. REMINDER BEHAVIOR

For the initial version, prefer in-app reminders based on saved schedule and due-date records.

- Store and interpret scheduled date/time consistently with an explicit time zone.
- Clearly distinguish upcoming, due and overdue states.
- Do not change clinician-provided instructions.
- Do not infer dosage or recommend medication changes.
- Do not claim that an in-app reminder is an emergency alert.
- Do not add SMS, email or push-notification services until the user approves a provider and the team can verify its setup.

## 10. CODING AND AGENT RULES

- Read `AGENTS.md` before editing.
- Inspect existing code before creating replacements.
- Make small, focused changes.
- Follow established project conventions.
- Validate all untrusted input on the server.
- Use consistent error response formats.
- Avoid duplicated logic and unnecessary abstractions.
- Add tests for new behavior and regressions.
- Do not use placeholder/mock code as a substitute for required functionality unless the user approves it.
- Do not silently change approved scope or architecture.
- If a tool, command, package, MCP server or integration is unavailable, report the exact limitation; do not pretend it worked.
- Do not expose secrets in terminal output or documentation.

## 11. REQUIRED STATUS REPORT FORMAT

At the end of each work session, report:

### Status
- Current phase:
- Overall status: Not started / In progress / Blocked / Complete

### Changes
- Files created:
- Files modified:
- Files intentionally left unchanged:

### Git
- Current branch:
- Working-tree status:
- Commit hash, if a commit was actually created:
- Push/merge status:

### Verification
| Check | Command | Result |
|---|---|---|
| Unit tests | | PASSED / FAILED / SKIPPED / NOT RUN |
| Integration tests | | PASSED / FAILED / SKIPPED / NOT RUN |
| Lint/format | | PASSED / FAILED / SKIPPED / NOT RUN |
| Build | | PASSED / FAILED / SKIPPED / NOT RUN |

### Handoff
- Workstream owner:
- Remaining work:
- Blockers:
- Decisions needed from the user/team:

## 12. FIRST ACTION TO TAKE NOW

Start with **PHASE 0 — Inspect and report**.

Do not immediately generate application code. First inspect the current repository, existing files, Git state, and installed tool versions. Then report the findings and propose the safest next scaffold actions. Preserve all existing user work.
