"""QA-02: care-plan and follow-up status transition tests."""

import unittest
from datetime import datetime, timezone

from backend.care_workflow.follow_ups import (
    apply_care_plan_transition,
    apply_follow_up_transition,
    can_transition_care_plan,
    can_transition_follow_up,
    care_plan_completion_allowed,
    follow_up_summary,
)

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)


class FollowUpTransitionTests(unittest.TestCase):
    def test_pending_can_complete(self):
        self.assertTrue(can_transition_follow_up("pending", "completed"))

    def test_pending_can_cancel(self):
        self.assertTrue(can_transition_follow_up("pending", "cancelled"))

    def test_completed_can_reopen(self):
        self.assertTrue(can_transition_follow_up("completed", "pending"))

    def test_pending_cannot_move_to_pending(self):
        self.assertFalse(can_transition_follow_up("pending", "pending"))

    def test_completed_cannot_be_cancelled(self):
        self.assertFalse(can_transition_follow_up("completed", "cancelled"))

    def test_completion_stamps_utc_time(self):
        updated = apply_follow_up_transition({"status": "pending"}, "completed", NOW)
        self.assertEqual(updated["status"], "completed")
        self.assertEqual(updated["completed_at"], "2026-12-04T12:00:00Z")

    def test_reopening_clears_completed_at(self):
        updated = apply_follow_up_transition(
            {"status": "completed", "completed_at": "2026-12-04T10:00:00Z"},
            "pending",
            NOW,
        )
        self.assertEqual(updated["status"], "pending")
        self.assertNotIn("completed_at", updated)

    def test_invalid_transition_raises(self):
        with self.assertRaises(ValueError):
            apply_follow_up_transition({"status": "completed"}, "cancelled", NOW)


class CarePlanTransitionTests(unittest.TestCase):
    def test_active_plan_can_archive(self):
        self.assertTrue(can_transition_care_plan("active", "archived", []))

    def test_archived_plan_is_terminal(self):
        self.assertFalse(can_transition_care_plan("archived", "active", []))

    def test_completion_blocked_while_follow_up_pending(self):
        follow_ups = [{"status": "pending"}, {"status": "completed"}]
        self.assertFalse(care_plan_completion_allowed(follow_ups))
        self.assertFalse(can_transition_care_plan("active", "completed", follow_ups))

    def test_completion_allowed_when_all_follow_ups_closed(self):
        follow_ups = [{"status": "completed"}, {"status": "cancelled"}]
        self.assertTrue(care_plan_completion_allowed(follow_ups))
        updated = apply_care_plan_transition(
            {"status": "active"}, "completed", follow_ups, NOW
        )
        self.assertEqual(updated["status"], "completed")
        self.assertEqual(updated["updated_at"], "2026-12-04T12:00:00Z")

    def test_completion_with_pending_follow_up_raises(self):
        with self.assertRaises(ValueError):
            apply_care_plan_transition(
                {"status": "active"}, "completed", [{"status": "pending"}], NOW
            )

    def test_follow_up_summary_counts_statuses(self):
        summary = follow_up_summary(
            [
                {"status": "pending"},
                {"status": "completed"},
                {"status": "completed"},
                {"status": "cancelled"},
            ]
        )
        self.assertEqual(summary, {"pending": 1, "completed": 2, "cancelled": 1})


if __name__ == "__main__":
    unittest.main()
