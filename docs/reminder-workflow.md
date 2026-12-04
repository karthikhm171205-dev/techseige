# CareBridge — Reminder Workflow Specification

**Task:** QA-01 (Yashashree)
**Status:** Implemented in `backend/care_workflow/`
**Scope:** In-app reminder evaluation and follow-up workflow only.

CareBridge is a care-coordination tool. Reminders are not emergency alerts, do
not prove a medicine was taken, and never change clinician instructions.

---

## 1. Time Model

| Item | Rule |
|---|---|
| Stored instants | Timezone-aware UTC (`2026-12-04T12:00:00Z`) |
| Calendar-only values | `YYYY-MM-DD` (for example `start_date`) |
| Schedule clock times | `HH:MM`, interpreted in the record's IANA zone |
| Zone names | IANA names (`UTC`, `America/New_York`) |
| Naive input | Treated as UTC |
| Input with an offset | Converted to UTC before comparison |

`UTC` is handled without the optional `tzdata` package. Other IANA zones need
`tzdata` on Windows (`pip install -r tests/requirements.txt`); Linux normally
ships the system zone database.

### Daylight saving

- **Spring-forward gap:** a local time that does not exist (for example 02:30
  on the US spring-forward day) is shifted forward one hour to 03:30.
- **Fall-back overlap:** an ambiguous local time is evaluated at the first
  occurrence (`fold=0`, the pre-transition offset).

These rules are implemented in `backend/care_workflow/timeutil.py` and covered
by `tests/test_timezones.py`.

---

## 2. Reminder States

Evaluation uses an explicit `now` so results are deterministic in tests.
Defaults:

- `upcoming_horizon = 24 hours`
- `due_grace = 1 hour`

| State | Rule | Notified when |
|---|---|---|
| `upcoming` | `scheduled_at > now` | `scheduled_at - now <= upcoming_horizon` |
| `due` | `scheduled_at <= now <= scheduled_at + due_grace` | Always |
| `overdue` | `now > scheduled_at + due_grace` | Always |

Boundaries are inclusive: the exact scheduled instant and the exact end of the
grace window are `due`; one microsecond later is `overdue`.

---

## 3. Record Evaluation

### Medications

- Only `status = active` records are evaluated.
- Each `schedule_times` entry is combined with the local calendar day and the
  record's IANA zone, then converted to UTC.
- Occurrences are generated for the local day of `now` plus the next day
  (`lookback_days = 0`, `lookahead_days = 1`). A dose from the previous local
  day is not re-notified, which avoids repeating stale reminders.
- `start_date` and optional `end_date` bound the generated dates.
- The `dosage_text` and `instructions` fields are passed through untouched; no
  dosage inference or medical advice is performed.

### Appointments

- Only `status = scheduled` records are evaluated.
- `scheduled_at` is compared in UTC; `timezone` is carried into the
  notification for display.
- `completed` and `cancelled` appointments produce no reminder.

### Follow-ups

- Only `status = pending` records are evaluated.
- `due_at` is compared in UTC; `completed` and `cancelled` follow-ups produce
  no reminder.

### Care plans

Care plans have no scheduled instant, so they do not produce upcoming/due/
overdue notifications. They gate follow-up completion (Section 4).

---

## 4. Care-Plan and Follow-Up Transitions

### Follow-up statuses

| Current | Allowed next | Notes |
|---|---|---|
| `pending` | `completed`, `cancelled` | Completing stamps `completed_at` |
| `completed` | `pending` | Reopening clears `completed_at` |
| `cancelled` | `pending` | Reopening clears `completed_at` |

`completed -> cancelled` and `pending -> pending` are invalid and raise
`ValueError` so the API can return `400`/`409` instead of guessing.

### Care-plan statuses

| Current | Allowed next | Notes |
|---|---|---|
| `active` | `completed`, `archived` | Completion requires every follow-up to be `completed` or `cancelled` |
| `completed` | `archived` | Archived is terminal |
| `archived` | none | No further transitions |

`follow_up_summary()` returns `{pending, completed, cancelled}` counts for
dashboards.

---

## 5. Notification Mapping

`generate_notifications(records, now)` returns a sorted list of dictionaries:

```json
{
  "type": "due",
  "category": "medication",
  "title": "Medication reminder: Demo Morning Tablet",
  "message": "Medication schedule is due (scheduled 2026-12-04T08:00:00Z).",
  "related_id": "med_demo_001",
  "scheduled_for": "2026-12-04T08:00:00Z",
  "timezone": "UTC",
  "status": "pending"
}
```

- `type` follows `docs/api-contract.md` (`upcoming`, `due`, `overdue`).
- `category` follows the database discriminator (`medication`, `appointment`,
  `follow_up`) from `NOTIFICATIONS_SCHEMA`.
- Sorting is by `scheduled_for`, then `category`, then `related_id`.

**Open interface mismatch (B-01):** the API contract uses `type` for the state
while `NOTIFICATIONS_SCHEMA` uses `type` for the category. The module exposes
both fields until Karthik and Vivek agree on one. See `docs/test-report.md`.

---

## 6. API Integration Points

| Function | Use |
|---|---|
| `evaluate_state(scheduled_at, now, due_grace)` | Single state check |
| `medication_occurrences(medication, now)` | Expand a schedule to UTC instants |
| `evaluate_medication(medication, now)` | Reminder evaluations for a medication |
| `evaluate_appointment(appointment, now)` | One appointment evaluation or `None` |
| `evaluate_follow_up(follow_up, now)` | One follow-up evaluation or `None` |
| `generate_notifications(records, now)` | Build the notification list |
| `apply_follow_up_transition(follow_up, target, now)` | Validated status update |
| `apply_care_plan_transition(plan, target, follow_ups, now)` | Validated plan update |
| `follow_up_summary(follow_ups)` | Dashboard counts |

The REST resources remain owned by Karthik; this module is pure logic with no
database or Flask imports so it can be wired in without changing its rules.

---

## 7. Safety Boundaries

- No diagnosis, triage, treatment advice, or dosage recommendation.
- No claim that a reminder was delivered or that medication was taken.
- No SMS, email, or push provider is used.
- Synthetic data only; see `tests/fixtures/synthetic_demo_data.json`.

---

## 8. Known Limitations

- Full Patient/Caregiver API journeys are blocked until the auth, database, and
  REST workstreams replace their scaffold stubs (B-02).
- Notification persistence, read/dismiss state, and delivery scheduling are not
  implemented here; the backend owner must persist the generated dictionaries.
- The 24-hour upcoming horizon and 1-hour due grace are defaults; the team may
  tune them, but the values must stay explicit in the API contract.
