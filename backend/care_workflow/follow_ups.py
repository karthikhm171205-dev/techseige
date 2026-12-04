"""Care-plan and follow-up status transitions.

The rules here are the shared contract between the API resources and the UI.
Callers persist the returned copy; no database access happens in this module.
"""

from .timeutil import utc_iso

FOLLOW_UP_TRANSITIONS = {
    "pending": frozenset({"completed", "cancelled"}),
    "completed": frozenset({"pending"}),
    "cancelled": frozenset({"pending"}),
}

CARE_PLAN_TRANSITIONS = {
    "active": frozenset({"completed", "archived"}),
    "completed": frozenset({"archived"}),
    "archived": frozenset(),
}

CLOSED_FOLLOW_UP_STATUSES = frozenset({"completed", "cancelled"})


def can_transition_follow_up(current, target):
    """Return whether ``current`` may move to ``target``."""
    return target in FOLLOW_UP_TRANSITIONS.get(current, frozenset())


def apply_follow_up_transition(follow_up, target, now):
    """Return a copy of ``follow_up`` moved to ``target``.

    Completing stamps ``completed_at``; reopening clears it. Invalid moves
    raise ``ValueError`` so the API can answer 400/409 instead of guessing.
    """
    current = follow_up.get("status", "pending")
    if not can_transition_follow_up(current, target):
        raise ValueError(
            f"cannot move follow-up from {current!r} to {target!r}"
        )
    updated = dict(follow_up)
    updated["status"] = target
    if target == "completed":
        updated["completed_at"] = utc_iso(now)
    else:
        updated.pop("completed_at", None)
    return updated


def all_follow_ups_closed(follow_ups):
    """True when every follow-up is completed or cancelled."""
    return all(
        item.get("status") in CLOSED_FOLLOW_UP_STATUSES for item in follow_ups
    )


def care_plan_completion_allowed(follow_ups):
    """A care plan may complete only when no follow-up is still pending."""
    return all_follow_ups_closed(follow_ups)


def can_transition_care_plan(current, target, follow_ups):
    """Return whether a care plan may move to ``target``."""
    if target not in CARE_PLAN_TRANSITIONS.get(current, frozenset()):
        return False
    if target == "completed":
        return care_plan_completion_allowed(follow_ups)
    return True


def apply_care_plan_transition(care_plan, target, follow_ups, now):
    """Return a copy of ``care_plan`` moved to ``target``.

    Completion is gated on all follow-ups being closed; archived is terminal.
    """
    current = care_plan.get("status", "active")
    if not can_transition_care_plan(current, target, follow_ups):
        if target == "completed":
            raise ValueError("all follow-ups must be completed or cancelled")
        raise ValueError(
            f"cannot move care plan from {current!r} to {target!r}"
        )
    updated = dict(care_plan)
    updated["status"] = target
    updated["updated_at"] = utc_iso(now)
    return updated


def follow_up_summary(follow_ups):
    """Count follow-ups by status for dashboards and the test report."""
    summary = {"pending": 0, "completed": 0, "cancelled": 0}
    for item in follow_ups:
        status = item.get("status", "pending")
        summary[status] = summary.get(status, 0) + 1
    return summary
