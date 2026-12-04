"""QA-03: reminder-state and notification evaluation tests."""

import unittest
from datetime import datetime, timedelta, timezone

from backend.care_workflow.reminders import (
    DUE,
    OVERDUE,
    UPCOMING,
    evaluate_appointment,
    evaluate_follow_up,
    evaluate_medication,
    evaluate_state,
    generate_notifications,
)

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)


class ReminderStateTests(unittest.TestCase):
    def test_future_is_upcoming(self):
        self.assertEqual(evaluate_state(NOW + timedelta(minutes=5), NOW), UPCOMING)

    def test_exact_scheduled_time_is_due(self):
        self.assertEqual(evaluate_state(NOW, NOW), DUE)

    def test_inside_grace_is_due(self):
        self.assertEqual(evaluate_state(NOW - timedelta(minutes=59), NOW), DUE)

    def test_exact_grace_boundary_is_due(self):
        self.assertEqual(evaluate_state(NOW - timedelta(hours=1), NOW), DUE)

    def test_past_grace_is_overdue(self):
        self.assertEqual(
            evaluate_state(NOW - timedelta(hours=1, seconds=1), NOW), OVERDUE
        )


class MedicationEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.medication = {
            "_id": "med_test_001",
            "name": "Synthetic Tablet",
            "schedule_times": ["08:00"],
            "start_date": "2026-12-01",
            "timezone": "UTC",
            "status": "active",
        }

    def test_today_dose_is_overdue_and_tomorrow_is_upcoming(self):
        results = evaluate_medication(self.medication, NOW)
        states = [item["state"] for item in results]
        self.assertEqual(states, [OVERDUE, UPCOMING])

    def test_dose_outside_horizon_is_not_notified(self):
        results = evaluate_medication(self.medication, NOW, horizon=timedelta(hours=1))
        self.assertEqual([item["state"] for item in results], [OVERDUE])

    def test_inactive_medication_has_no_occurrences(self):
        self.medication["status"] = "stopped"
        self.assertEqual(evaluate_medication(self.medication, NOW), [])

    def test_end_date_excludes_later_occurrences(self):
        self.medication["end_date"] = "2026-12-04"
        results = evaluate_medication(self.medication, NOW)
        self.assertEqual([item["state"] for item in results], [OVERDUE])

    def test_missing_timezone_is_rejected(self):
        self.medication.pop("timezone")
        with self.assertRaises(KeyError):
            evaluate_medication(self.medication, NOW)


class AppointmentEvaluationTests(unittest.TestCase):
    def test_scheduled_appointment_is_upcoming(self):
        appointment = {
            "_id": "appt_test_001",
            "title": "Synthetic Check-up",
            "scheduled_at": "2026-12-04T12:30:00Z",
            "timezone": "UTC",
            "status": "scheduled",
        }
        result = evaluate_appointment(appointment, NOW)
        self.assertEqual(result["state"], UPCOMING)

    def test_cancelled_appointment_is_skipped(self):
        appointment = {
            "_id": "appt_test_002",
            "scheduled_at": "2026-12-04T12:30:00Z",
            "status": "cancelled",
        }
        self.assertIsNone(evaluate_appointment(appointment, NOW))

    def test_completed_appointment_is_skipped(self):
        appointment = {
            "_id": "appt_test_003",
            "scheduled_at": "2026-12-04T11:00:00Z",
            "status": "completed",
        }
        self.assertIsNone(evaluate_appointment(appointment, NOW))


class FollowUpEvaluationTests(unittest.TestCase):
    def test_pending_follow_up_is_due(self):
        follow_up = {
            "_id": "fu_test_001",
            "title": "Synthetic Follow-up",
            "due_at": "2026-12-04T11:30:00Z",
            "timezone": "UTC",
            "status": "pending",
        }
        result = evaluate_follow_up(follow_up, NOW)
        self.assertEqual(result["state"], DUE)

    def test_completed_follow_up_is_skipped(self):
        follow_up = {
            "_id": "fu_test_002",
            "due_at": "2026-12-04T11:30:00Z",
            "status": "completed",
        }
        self.assertIsNone(evaluate_follow_up(follow_up, NOW))


class NotificationGenerationTests(unittest.TestCase):
    def test_notification_shape_and_order(self):
        records = {
            "medications": [
                {
                    "_id": "med_test_001",
                    "name": "Synthetic Tablet",
                    "schedule_times": ["08:00"],
                    "start_date": "2026-12-01",
                    "timezone": "UTC",
                    "status": "active",
                }
            ],
            "appointments": [
                {
                    "_id": "appt_test_001",
                    "title": "Synthetic Check-up",
                    "scheduled_at": "2026-12-04T12:30:00Z",
                    "timezone": "UTC",
                    "status": "scheduled",
                }
            ],
            "follow_ups": [
                {
                    "_id": "fu_test_001",
                    "title": "Synthetic Follow-up",
                    "due_at": "2026-12-04T11:30:00Z",
                    "timezone": "UTC",
                    "status": "pending",
                }
            ],
        }
        notifications = generate_notifications(records, NOW)
        self.assertEqual(
            [item["category"] for item in notifications],
            ["medication", "follow_up", "appointment", "medication"],
        )
        self.assertEqual(
            [item["scheduled_for"] for item in notifications],
            [
                "2026-12-04T08:00:00Z",
                "2026-12-04T11:30:00Z",
                "2026-12-04T12:30:00Z",
                "2026-12-05T08:00:00Z",
            ],
        )
        for item in notifications:
            self.assertIn(item["type"], (UPCOMING, DUE, OVERDUE))
            self.assertEqual(item["status"], "pending")
            self.assertEqual(item["timezone"], "UTC")
            self.assertTrue(item["title"])
            self.assertTrue(item["message"])

    def test_no_notifications_for_empty_records(self):
        self.assertEqual(generate_notifications({}, NOW), [])


if __name__ == "__main__":
    unittest.main()
