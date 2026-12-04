"""QA-05/QA-06: synthetic-data workflow integration and full API journey tests."""

import json
import os
import unittest
from pathlib import Path

from backend.app import create_app
from backend.care_workflow.follow_ups import follow_up_summary
from backend.care_workflow.reminders import generate_notifications

try:
    import mongomock
except ImportError:  # pragma: no cover - optional in pure-stdlib runs
    mongomock = None

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_demo_data.json"


def load_demo_data():
    with FIXTURE.open(encoding="utf-8") as handle:
        return json.load(handle)


def _make_e2e_client():
    if os.getenv("CAREBRIDGE_E2E") == "1" and os.getenv("MONGO_URI"):
        return create_app({"TESTING": True}).test_client()
    if mongomock is not None:
        return create_app(
            {
                "TESTING": True,
                "DB": mongomock.MongoClient().carebridge,
                "JWT_SECRET_KEY": "carebridge-e2e-synthetic-test-secret-key",
            }
        ).test_client()
    return None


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
    mongomock is not None or os.getenv("CAREBRIDGE_E2E") == "1",
    "requires mongomock or CAREBRIDGE_E2E=1 with live MongoDB",
)
class PatientCaregiverDoctorJourneyTests(unittest.TestCase):
    def setUp(self):
        self.client = _make_e2e_client()
        self.assertIsNotNone(self.client)

    def _register_and_login(self, name, email, role):
        reg = self.client.post(
            "/api/auth/register",
            json={
                "name": name,
                "email": email,
                "password": "SyntheticPass123!",
                "role": role,
            },
        )
        self.assertEqual(reg.status_code, 201, reg.get_json())
        user_id = reg.get_json()["user_id"]
        login = self.client.post(
            "/api/auth/login",
            json={"email": email, "password": "SyntheticPass123!"},
        )
        self.assertEqual(login.status_code, 200, login.get_json())
        token = login.get_json()["token"]
        return user_id, {"Authorization": f"Bearer {token}"}

    def test_patient_caregiver_and_doctor_direct_access_journey(self):
        patient_id, patient_headers = self._register_and_login(
            "Demo Patient", "patient.demo@example.test", "patient"
        )
        profile = self.client.post(
            "/api/patients",
            json={
                "full_name": "Demo Patient",
                "date_of_birth": "1990-05-10",
                "allergies": ["pollen"],
            },
            headers=patient_headers,
        )
        self.assertEqual(profile.status_code, 201, profile.get_json())

        medication = self.client.post(
            "/api/medications",
            json={
                "patient_id": patient_id,
                "name": "Demo Morning Tablet",
                "dosage_text": "10mg",
                "schedule_times": ["08:00"],
                "start_date": "2026-12-01",
                "timezone": "UTC",
            },
            headers=patient_headers,
        )
        self.assertEqual(medication.status_code, 201, medication.get_json())

        public_report = self.client.post(
            "/api/reports",
            json={
                "title": "Routine Checkup",
                "report_type": "vitals",
                "summary": "Vitals recorded during routine visit.",
                "caregiver_visible": True,
            },
            headers=patient_headers,
        )
        self.assertEqual(public_report.status_code, 201)

        restricted_report = self.client.post(
            "/api/reports",
            json={
                "title": "Private Specialist Note",
                "report_type": "clinical_note",
                "summary": "Sensitive condition details kept private from family caregiver.",
                "caregiver_visible": False,
            },
            headers=patient_headers,
        )
        self.assertEqual(restricted_report.status_code, 201)
        restricted_id = restricted_report.get_json()["report_id"]

        caregiver_id, caregiver_headers = self._register_and_login(
            "Demo Caregiver", "caregiver.demo@example.test", "caregiver"
        )

        # Unlinked caregiver is denied
        self.assertEqual(
            self.client.get(
                f"/api/patients/{patient_id}", headers=caregiver_headers
            ).status_code,
            403,
        )

        # Patient explicitly approves caregiver
        linked = self.client.post(
            "/api/caregivers",
            json={"caregiver_id": caregiver_id},
            headers=patient_headers,
        )
        self.assertEqual(linked.status_code, 201)

        # Linked caregiver sees profile and ONLY caregiver-visible report
        self.assertEqual(
            self.client.get(
                f"/api/patients/{patient_id}", headers=caregiver_headers
            ).status_code,
            200,
        )
        cg_reports = self.client.get(
            f"/api/reports?patient_id={patient_id}", headers=caregiver_headers
        )
        self.assertEqual(cg_reports.status_code, 200)
        self.assertEqual(cg_reports.get_json()["count"], 1)
        self.assertEqual(
            self.client.get(
                f"/api/reports/{restricted_id}", headers=caregiver_headers
            ).status_code,
            403,
        )

        # Doctor logs in and gets direct access WITHOUT patient approval, including hidden report
        _, doctor_headers = self._register_and_login(
            "Demo Doctor", "doctor.demo@example.test", "doctor"
        )
        self.assertEqual(
            self.client.get(
                f"/api/patients/{patient_id}", headers=doctor_headers
            ).status_code,
            200,
        )
        dr_reports = self.client.get(
            f"/api/reports?patient_id={patient_id}", headers=doctor_headers
        )
        self.assertEqual(dr_reports.status_code, 200)
        self.assertEqual(dr_reports.get_json()["count"], 2)
        self.assertEqual(
            self.client.get(
                f"/api/reports/{restricted_id}", headers=doctor_headers
            ).status_code,
            200,
        )

        # Revoking caregiver denies them immediately while doctor retains direct access
        revoked = self.client.post(
            "/api/caregivers/revoke",
            json={"caregiver_id": caregiver_id},
            headers=patient_headers,
        )
        self.assertEqual(revoked.status_code, 200)
        self.assertEqual(
            self.client.get(
                f"/api/patients/{patient_id}", headers=caregiver_headers
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                f"/api/reports/{restricted_id}", headers=doctor_headers
            ).status_code,
            200,
        )


if __name__ == "__main__":
    unittest.main()
