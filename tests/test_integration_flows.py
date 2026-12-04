"""QA-05/QA-06: synthetic-data workflow integration and gated API journey.

The workflow-level integration runs now. The full Patient/Caregiver journey is
gated because the auth, database, and REST resources it needs are still
scaffold stubs on ``main``; see docs/test-report.md.
"""

import json
import os
import unittest
from pathlib import Path

from backend.app import create_app
from backend.care_workflow.follow_ups import follow_up_summary
from backend.care_workflow.reminders import generate_notifications

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_demo_data.json"


def load_demo_data():
    with FIXTURE.open(encoding="utf-8") as handle:
        return json.load(handle)


class SyntheticWorkflowIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.data = load_demo_data()

    def test_demo_data_is_synthetic(self):
        text = FIXTURE.read_text(encoding="utf-8").lower()
        self.assertIn("synthetic", text)
        self.assertIn("example.test", text)

    def test_notification_pipeline_from_demo_records(self):
        notifications = generate_notifications(self.data, self.data["now"])
        self.assertEqual(
            [item["category"] for item in notifications],
            ["medication", "follow_up", "appointment", "medication", "medication"],
        )
        self.assertEqual(
            [item["type"] for item in notifications],
            ["overdue", "due", "upcoming", "upcoming", "upcoming"],
        )
        self.assertEqual(
            [item["scheduled_for"] for item in notifications],
            [
                "2026-12-04T08:00:00Z",
                "2026-12-04T11:30:00Z",
                "2026-12-04T13:00:00Z",
                "2026-12-04T23:00:00Z",
                "2026-12-05T08:00:00Z",
            ],
        )

    def test_closed_records_are_not_notified(self):
        categories = {
            item["related_id"]
            for item in generate_notifications(self.data, self.data["now"])
        }
        self.assertNotIn("med_demo_003", categories)
        self.assertNotIn("appt_demo_002", categories)
        self.assertNotIn("fu_demo_002", categories)

    def test_follow_up_summary_from_demo_records(self):
        self.assertEqual(
            follow_up_summary(self.data["follow_ups"]),
            {"pending": 1, "completed": 1, "cancelled": 0},
        )

    def test_flask_health_endpoint(self):
        response = create_app().test_client().get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")


@unittest.skipUnless(
    os.getenv("CAREBRIDGE_E2E") == "1",
    "requires merged auth/database/REST workstreams; see docs/test-report.md",
)
class PatientCaregiverJourneyTests(unittest.TestCase):
    def test_patient_and_caregiver_journey(self):
        client = create_app().test_client()

        patient = client.post(
            "/api/auth/register",
            json={
                "name": "Demo Patient",
                "email": "patient.demo@example.test",
                "password": "SyntheticPass123!",
                "role": "patient",
            },
        )
        self.assertEqual(patient.status_code, 201)
        patient_token = client.post(
            "/api/auth/login",
            json={
                "email": "patient.demo@example.test",
                "password": "SyntheticPass123!",
            },
        ).get_json()["token"]
        patient_headers = {"Authorization": f"Bearer {patient_token}"}

        medication = client.post(
            "/api/medications",
            json={
                "patient_id": patient.get_json()["user_id"],
                "name": "Demo Morning Tablet",
                "schedule_times": ["08:00"],
                "start_date": "2026-12-01",
                "timezone": "UTC",
            },
            headers=patient_headers,
        )
        self.assertEqual(medication.status_code, 201)

        caregiver = client.post(
            "/api/auth/register",
            json={
                "name": "Demo Caregiver",
                "email": "caregiver.demo@example.test",
                "password": "SyntheticPass123!",
                "role": "caregiver",
            },
        )
        self.assertEqual(caregiver.status_code, 201)
        caregiver_token = client.post(
            "/api/auth/login",
            json={
                "email": "caregiver.demo@example.test",
                "password": "SyntheticPass123!",
            },
        ).get_json()["token"]
        caregiver_headers = {"Authorization": f"Bearer {caregiver_token}"}

        denied = client.get(
            f"/api/patients/{patient.get_json()['user_id']}",
            headers=caregiver_headers,
        )
        self.assertEqual(denied.status_code, 403)

        linked = client.post(
            "/api/caregivers",
            json={"caregiver_id": caregiver.get_json()["user_id"]},
            headers=patient_headers,
        )
        self.assertEqual(linked.status_code, 201)
        allowed = client.get(
            f"/api/patients/{patient.get_json()['user_id']}",
            headers=caregiver_headers,
        )
        self.assertEqual(allowed.status_code, 200)

        revoked = client.post(
            "/api/caregivers/revoke",
            json={"caregiver_id": caregiver.get_json()["user_id"]},
            headers=patient_headers,
        )
        self.assertEqual(revoked.status_code, 200)
        denied_after_revoke = client.get(
            f"/api/patients/{patient.get_json()['user_id']}",
            headers=caregiver_headers,
        )
        self.assertEqual(denied_after_revoke.status_code, 403)


if __name__ == "__main__":
    unittest.main()
