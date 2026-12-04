"""Reminder-state evaluation and in-app notification generation.

Pure functions: no database or Flask imports, and callers pass ``now`` so the
same record can be evaluated deterministically in tests. The workflow rules are
documented in ``docs/reminder-workflow.md``.
"""

from datetime import timedelta, timezone

from .timeutil import get_zone, local_instant, parse_date, parse_datetime, utc_iso

UPCOMING = "upcoming"
DUE = "due"
OVERDUE = "overdue"
STATES = (UPCOMING, DUE, OVERDUE)

DEFAULT_UPCOMING_HORIZON = timedelta(hours=24)
DEFAULT_DUE_GRACE = timedelta(hours=1)
DEFAULT_LOOKBACK_DAYS = 0
DEFAULT_LOOKAHEAD_DAYS = 1


def evaluate_state(scheduled_at, now, due_grace=DEFAULT_DUE_GRACE):
    """Classify a scheduled instant as upcoming, due, or overdue.

    Boundaries are inclusive: the exact scheduled instant and the exact end of
    the grace window are both ``due``; one second later is ``overdue``.
    """
    scheduled = parse_datetime(scheduled_at)
    current = parse_datetime(now)
    if scheduled > current:
        return UPCOMING
    if current <= scheduled + due_grace:
        return DUE
    return OVERDUE


def is_within_horizon(scheduled_at, now, horizon=DEFAULT_UPCOMING_HORIZON):
    """True when an upcoming item is close enough to notify about."""
    return parse_datetime(scheduled_at) - parse_datetime(now) <= horizon


def medication_occurrences(
    medication,
    now,
    lookback_days=DEFAULT_LOOKBACK_DAYS,
    lookahead_days=DEFAULT_LOOKAHEAD_DAYS,
):
    """Expand a medication schedule into UTC occurrences around ``now``.

    Clock times are local to the medication's IANA zone. Only active records
    and dates inside ``start_date``/``end_date`` are returned.
    """
    if medication.get("status", "active") != "active":
        return []
    zone = get_zone(medication["timezone"])
    current = parse_datetime(now)
    today = current.astimezone(zone).date()
    start = parse_date(medication["start_date"]) if medication.get("start_date") else None
    end = parse_date(medication["end_date"]) if medication.get("end_date") else None

    occurrences = []
    for offset in range(-lookback_days, lookahead_days + 1):
        day = today + timedelta(days=offset)
        if start and day < start:
            continue
        if end and day > end:
            continue
        for clock in medication.get("schedule_times", []):
            occurrences.append(
                local_instant(day, clock, medication["timezone"]).astimezone(
                    timezone.utc
                )
            )
    return sorted(occurrences)


def _evaluate_record(record, scheduled_at, now, horizon, due_grace):
    state = evaluate_state(scheduled_at, now, due_grace)
    if state == UPCOMING and not is_within_horizon(scheduled_at, now, horizon):
        return None
    return state


def evaluate_medication(
    medication, now, horizon=DEFAULT_UPCOMING_HORIZON, due_grace=DEFAULT_DUE_GRACE
):
    """Return reminder evaluations for every relevant dose occurrence."""
    results = []
    for occurrence in medication_occurrences(medication, now):
        state = _evaluate_record(medication, occurrence, now, horizon, due_grace)
        if state is None:
            continue
        results.append(
            {
                "category": "medication",
                "state": state,
                "scheduled_at": occurrence,
                "timezone": medication["timezone"],
                "record": medication,
            }
        )
    return results


def evaluate_appointment(
    appointment, now, horizon=DEFAULT_UPCOMING_HORIZON, due_grace=DEFAULT_DUE_GRACE
):
    """Evaluate a scheduled appointment, or return ``None`` if it is closed."""
    if appointment.get("status", "scheduled") != "scheduled":
        return None
    scheduled = parse_datetime(appointment["scheduled_at"])
    state = _evaluate_record(appointment, scheduled, now, horizon, due_grace)
    if state is None:
        return None
    return {
        "category": "appointment",
        "state": state,
        "scheduled_at": scheduled,
        "timezone": appointment.get("timezone", "UTC"),
        "record": appointment,
    }


def evaluate_follow_up(
    follow_up, now, horizon=DEFAULT_UPCOMING_HORIZON, due_grace=DEFAULT_DUE_GRACE
):
    """Evaluate a pending follow-up, or return ``None`` if it is closed."""
    if follow_up.get("status", "pending") != "pending":
        return None
    due_at = parse_datetime(follow_up["due_at"])
    state = _evaluate_record(follow_up, due_at, now, horizon, due_grace)
    if state is None:
        return None
    return {
        "category": "follow_up",
        "state": state,
        "scheduled_at": due_at,
        "timezone": follow_up.get("timezone", "UTC"),
        "record": follow_up,
    }


def _related_id(record):
    value = record.get("_id", record.get("id"))
    return str(value) if value is not None else None


def _title(category, record):
    if category == "medication":
        return f"Medication reminder: {record.get('name', 'unnamed')}"
    if category == "appointment":
        return f"Appointment reminder: {record.get('title', 'untitled')}"
    return f"Follow-up reminder: {record.get('title', 'untitled')}"


def _message(category, state, scheduled_iso):
    if category == "medication":
        return f"Medication schedule is {state} (scheduled {scheduled_iso})."
    if category == "appointment":
        return f"Appointment is {state} (scheduled {scheduled_iso})."
    return f"Follow-up task is {state} (due {scheduled_iso})."


def _notification(evaluation):
    category = evaluation["category"]
    state = evaluation["state"]
    scheduled_iso = utc_iso(evaluation["scheduled_at"])
    record = evaluation["record"]
    return {
        # API contract uses type=upcoming|due|overdue; category is the DB
        # discriminator. See bug B-01 in docs/test-report.md.
        "type": state,
        "category": category,
        "title": _title(category, record),
        "message": _message(category, state, scheduled_iso),
        "related_id": _related_id(record),
        "scheduled_for": scheduled_iso,
        "timezone": evaluation["timezone"],
        "status": "pending",
    }


def generate_notifications(
    records, now, horizon=DEFAULT_UPCOMING_HORIZON, due_grace=DEFAULT_DUE_GRACE
):
    """Build in-app notifications from medication/appointment/follow-up records.

    ``records`` is a mapping with optional ``medications``, ``appointments`` and
    ``follow_ups`` lists. The result is sorted by scheduled time.
    """
    evaluations = []
    for medication in records.get("medications", []):
        evaluations.extend(evaluate_medication(medication, now, horizon, due_grace))
    for appointment in records.get("appointments", []):
        result = evaluate_appointment(appointment, now, horizon, due_grace)
        if result:
            evaluations.append(result)
    for follow_up in records.get("follow_ups", []):
        result = evaluate_follow_up(follow_up, now, horizon, due_grace)
        if result:
            evaluations.append(result)

    notifications = [_notification(item) for item in evaluations]
    return sorted(
        notifications,
        key=lambda item: (
            item["scheduled_for"],
            item["category"],
            item["related_id"] or "",
        ),
    )
