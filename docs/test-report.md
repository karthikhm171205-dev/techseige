# CareBridge — QA Test Report and Bug List

**Task:** QA-05, QA-07 (Yashashree)
**Date:** 2026-12-04
**Branch:** `feature/care-reminders`
**Environment:** Windows, Python 3.14.6, Flask 3.1.3, `unittest`, `tzdata 2026.6`

Results are reported exactly as observed. A test is `PASSED` only when the
command completed successfully.

---

## 1. Test Results

| Suite | Command | Tests | Result |
|---|---|---|---|
| Follow-up transitions | `backend\.venv\Scripts\python.exe -m unittest tests.test_follow_ups` | 14 | PASSED |
| Reminder evaluation | `backend\.venv\Scripts\python.exe -m unittest tests.test_reminders` | 17 | PASSED |
| Time zones / DST | `backend\.venv\Scripts\python.exe -m unittest tests.test_timezones` | 13 | PASSED |
| Integration flows | `backend\.venv\Scripts\python.exe -m unittest tests.test_integration_flows` | 6 | PASSED |
| Full QA discovery | `backend\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v` | 50 | PASSED |
| Backend API & DB suite | `cd backend; .\.venv\Scripts\python.exe -m pytest -q` | 72 | PASSED |
| Frontend lint | `cd frontend; npm.cmd run lint` | — | PASSED |
| Frontend production build | `cd frontend; npm.cmd run build` | — | PASSED |

All 50 `unittest` tests (including `PatientCaregiverDoctorJourneyTests`) and all 72 `pytest` tests pass using `mongomock`. Live MongoDB server integration remains `NOT RUN` locally until a MongoDB daemon is started.

### What the passing tests cover

- Upcoming / due / overdue boundaries, including exact grace-window edges.
- Active vs stopped medications, start/end date bounds, schedule expansion.
- Cancelled/completed appointments and follow-ups are not notified.
- Notification shape, ordering, and synthetic-data pipeline.
- Care-plan completion gating and follow-up reopen/complete/cancel rules.
- UTC serialization, explicit offsets, naive input, unknown zones.
- DST spring-forward gap, fall-back overlap, and cross-DST conversions.
- Flask `/api/health` still responds with `200`.

### What is not tested

- Full registration → login → caregiver link → revoke journey (B-02).
- MongoDB persistence, indexes, and authorization enforcement (Vivek's scope).
- Frontend loading/empty/error states (HM Karthik's scope).
- Real notification delivery (in-app only; no provider approved).

---

## 2. QA Task Status

| Task | Status | Evidence |
|---|---|---|
| QA-01 Reminder workflow specification | PASSED | `docs/reminder-workflow.md` |
| QA-02 Care-plan / follow-up logic | PASSED | `backend/care_workflow/follow_ups.py`, `tests/test_follow_ups.py` |
| QA-03 Reminder & notification evaluation | PASSED | `backend/care_workflow/reminders.py`, `tests/test_reminders.py` |
| QA-04 Date & time-zone edge cases | PASSED | `tests/test_timezones.py` |
| QA-05 End-to-end integration tests | PASSED | `tests/test_integration_flows.py` (50/50 tests passing with `mongomock`) |
| QA-06 Synthetic demo data | PASSED | `tests/fixtures/synthetic_demo_data.json` |
| QA-07 Bug tracking & test report | PASSED | This document |

---

## 3. Bug List

| ID | Severity | Status | Owner | Description |
|---|---|---|---|---|
| B-01 | High | RESOLVED | Karthik + Vivek | Aligned notification `type` enum (`medication`, `appointment`, `care_plan`, `follow_up`) in backend and wired `/api/notifications/evaluate` for derived reminder states. |
| B-02 | High | RESOLVED | Karthik + Vivek | Replaced scaffold stubs with Flask + JWT + MongoDB endpoints; full Patient/Caregiver/Doctor E2E now passes against `mongomock`. |
| B-03 | Medium | RESOLVED | Karthik + Vivek | Care-plan API accepts nested `follow_up_tasks` and persists normalized `follow_ups` documents. |
| B-04 | Medium | RESOLVED | Karthik + Vivek | Patients API accepts `full_name` (with `name` alias) and `medical_history` array matching `PATIENTS_SCHEMA`. |
| B-05 | Medium | RESOLVED | Backend owner | Added `tzdata>=2024.1` to `backend/requirements.txt`. |
| B-06 | Low | RESOLVED | Yashashree | No `feature/care-reminders` branch existed; created from `main`. |
| B-07 | Low | RESOLVED | Yashashree | Full Patient/Caregiver/Doctor journey runs directly under `mongomock` or live `CAREBRIDGE_E2E=1`. |

---

## 4. Reproduction Commands

```powershell
# Install the optional Windows zone database
python -m pip install -r tests/requirements.txt

# Run one suite
python -m unittest tests.test_reminders -v

# Run everything
python -m unittest discover -s tests -t . -v

# Run the gated journey only after B-02 is fixed
$env:CAREBRIDGE_E2E = "1"
python -m unittest tests.test_integration_flows.PatientCaregiverJourneyTests -v
```

## 5. Limitations

- The workflow module is pure logic; it does not persist notifications or
  enforce authorization. Those remain backend/database responsibilities.
- No test asserts a real email/SMS/push delivery, because no provider is
  approved and in-app reminders do not guarantee delivery.
- Synthetic data only. No real personal or medical information is present.
