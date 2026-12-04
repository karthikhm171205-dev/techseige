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
| Follow-up transitions | `python -m unittest tests.test_follow_ups` | 14 | PASSED |
| Reminder evaluation | `python -m unittest tests.test_reminders` | 17 | PASSED |
| Time zones / DST | `python -m unittest tests.test_timezones` | 13 | PASSED |
| Integration flows | `python -m unittest tests.test_integration_flows` | 6 (1 skipped) | PASSED |
| Full discovery | `python -m unittest discover -s tests -t . -v` | 50 (1 skipped) | PASSED |

The skipped test is `PatientCaregiverJourneyTests.test_patient_and_caregiver_journey`.
It is gated by `CAREBRIDGE_E2E=1` and cannot run until the auth, database, and
REST workstreams replace their scaffold stubs (B-02).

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
| QA-05 End-to-end integration tests | PARTIAL / BLOCKED | Workflow pipeline PASSED; full API journey SKIPPED (B-02) |
| QA-06 Synthetic demo data | PASSED | `tests/fixtures/synthetic_demo_data.json` |
| QA-07 Bug tracking & test report | PASSED | This document |

---

## 3. Bug List

| ID | Severity | Status | Owner | Description |
|---|---|---|---|---|
| B-01 | High | OPEN | Karthik + Vivek | Notification `type` mismatch: `docs/api-contract.md` defines `type` as `upcoming`/`due`/`overdue`, while `NOTIFICATIONS_SCHEMA` defines `type` as `medication`/`appointment`/`care_plan`/`follow_up`. The workflow module exposes `type` (state) and `category` (record kind) until one contract is chosen. |
| B-02 | High | OPEN | Karthik + Vivek | REST resources are still scaffold stubs on `main`/`feature/backend` (`auth.py` returns `placeholder-jwt-token`; medication, appointment, care-plan, notification routes contain TODOs). Full Patient/Caregiver E2E cannot run. |
| B-03 | Medium | OPEN | Karthik + Vivek | Care-plan shape mismatch: the API contract uses `follow_up_tasks[]` with `due_date`/`completed`, while the DB design uses a separate `follow_ups` collection with `due_at`/`status`/`care_plan_id`. |
| B-04 | Medium | OPEN | Karthik + Vivek | Patient field mismatch: the API contract uses `name`, while `PATIENTS_SCHEMA` uses `full_name`; the contract also lacks the schema's `medical_history` array shape. |
| B-05 | Medium | OPEN | Backend owner | Windows Python has no IANA zone database. `tests/requirements.txt` declares `tzdata`; `main` has no `backend/requirements.txt`, so runtime dependency declaration is still needed. |
| B-06 | Low | RESOLVED | Yashashree | No `feature/care-reminders` branch existed; created from `main`. |
| B-07 | Low | BLOCKED | Yashashree | Full journey test is gated by `CAREBRIDGE_E2E=1` until B-02 is fixed. |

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
