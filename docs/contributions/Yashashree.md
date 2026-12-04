# Yashashree — Contribution Log

**Role:** Care features and integration testing
**Branch:** `feature/care-reminders`
**Commit:** `2332d21`

---

## 2026-12-04 — QA-01 to QA-07

### Work undertaken

- **QA-01:** Wrote the reminder workflow specification covering states,
  time-zone handling, DST policy, notification mapping, and safety boundaries.
- **QA-02:** Implemented care-plan and follow-up status transitions, including
  completion gating and reopen rules.
- **QA-03:** Implemented reminder-state evaluation and in-app notification
  generation for medications, appointments, and follow-ups.
- **QA-04:** Added UTC/local serialization, boundary, DST-gap, and DST-overlap
  tests.
- **QA-05:** Added workflow-level integration tests and a gated full
  Patient/Caregiver journey test. The full journey is blocked by B-02.
- **QA-06:** Added a synthetic demo dataset with no real personal or medical
  information.
- **QA-07:** Recorded the test report and factual bug list.

### Files created

- `backend/care_workflow/__init__.py`
- `backend/care_workflow/timeutil.py`
- `backend/care_workflow/reminders.py`
- `backend/care_workflow/follow_ups.py`
- `tests/__init__.py`
- `tests/requirements.txt`
- `tests/fixtures/synthetic_demo_data.json`
- `tests/test_reminders.py`
- `tests/test_follow_ups.py`
- `tests/test_timezones.py`
- `tests/test_integration_flows.py`
- `docs/reminder-workflow.md`
- `docs/test-report.md`
- `docs/contributions/Yashashree.md`

### Files modified

- `Task Split.md` — QA checkboxes updated with the real status.
- `CareBridge Task Completion Log.md` — verified QA entries added.

### Technical decisions

- Reminder logic is pure Python with an explicit `now` argument, so it is
  deterministic and does not require MongoDB or Flask.
- Stored instants are UTC; schedule clock times are interpreted in the record's
  IANA zone.
- Defaults: 24-hour upcoming horizon and 1-hour due grace. Boundaries are
  inclusive.
- DST spring-forward gaps shift one hour forward; fall-back overlaps use the
  first occurrence.
- Care plans complete only when every follow-up is completed or cancelled.
- Notifications expose `type` (state) and `category` (record kind) because the
  API contract and database schema currently disagree (B-01).

### Tests run and outcomes

| Check | Command | Result |
|---|---|---|
| Follow-up transitions | `python -m unittest tests.test_follow_ups` | PASSED (14) |
| Reminder evaluation | `python -m unittest tests.test_reminders` | PASSED (17) |
| Time zones / DST | `python -m unittest tests.test_timezones` | PASSED (13) |
| Integration flows | `python -m unittest tests.test_integration_flows` | PASSED (6, 1 skipped) |
| Full discovery | `python -m unittest discover -s tests -t . -v` | PASSED (50, 1 skipped) |

### Shared work vs individual work

- Individual: the `backend/care_workflow/` module, `tests/`, and the two QA
  documents.
- Shared: `Task Split.md` and `CareBridge Task Completion Log.md` status
  updates only. No frontend, REST resource, database, or auth files were
  changed.

### Blockers

- **B-02:** The full Patient/Caregiver API journey cannot run because the auth,
  patient, caregiver, medication, appointment, care-plan, and notification
  routes are still scaffold stubs on `main`/`feature/backend`.
- **B-01/B-03/B-04:** API contract and database schema shapes differ; the
  owners need to agree before wiring the module into the REST resources.
- **B-05:** Windows needs the `tzdata` package for non-UTC zones.

## 2026-12-04 — QA-05 Full E2E Journey Resolution

- Updated `tests/test_integration_flows.py` (`PatientCaregiverDoctorJourneyTests`) to exercise patient registration, profile creation, medication schedule, caregiver approval/revocation, caregiver report visibility filtering, and doctor direct access without prior permission.
- Verified `backend\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v` — PASSED (50 tests, 0 skipped).
- Updated `docs/test-report.md` marking B-01..B-07 as resolved.
