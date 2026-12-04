"""Tests for photo/file uploads and CareBridge Assistant chatbot endpoints."""

from io import BytesIO

import mongomock
import pytest

from app import create_app
from tests.test_api import auth, login, patient_session, register


@pytest.fixture
def upload_client(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "DB": mongomock.MongoClient().carebridge,
            "JWT_SECRET_KEY": "carebridge-test-secret-key-32-bytes-min",
            "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        }
    )
    return application.test_client()


def test_upload_attach_to_report_and_medication_with_role_guards(upload_client):
    patient_token, patient_id = patient_session(upload_client, "up-pat@example.test")
    cg_id = register(upload_client, "up-cg@example.test", "caregiver", "Caregiver")
    cg_token = login(upload_client, "up-cg@example.test")
    register(upload_client, "up-dr@example.test", "doctor", "Dr. Hospital")
    dr_token = login(upload_client, "up-dr@example.test")

    # Approve caregiver
    assert (
        upload_client.post(
            "/api/caregivers",
            json={"caregiver_id": cg_id},
            headers=auth(patient_token),
        ).status_code
        == 201
    )

    # Upload a medication bottle photo
    med_upload = upload_client.post(
        "/api/uploads",
        data={
            "patient_id": patient_id,
            "category": "medication",
            "file": (BytesIO(b"\x89PNG\r\n\x1a\nfake-png"), "pill_bottle.png"),
        },
        content_type="multipart/form-data",
        headers=auth(patient_token),
    )
    assert med_upload.status_code == 201, med_upload.get_json()
    med_att = med_upload.get_json()["attachment"]
    assert med_att["filename"] == "pill_bottle.png"

    med_resp = upload_client.post(
        "/api/medications",
        json={
            "patient_id": patient_id,
            "name": "Amoxicillin",
            "dosage_text": "500mg",
            "schedule_times": ["08:00"],
            "start_date": "2026-12-01",
            "timezone": "UTC",
            "attachments": [med_att],
        },
        headers=auth(patient_token),
    )
    assert med_resp.status_code == 201, med_resp.get_json()
    fetched_med = upload_client.get(
        f"/api/medications/{med_resp.get_json()['medication_id']}",
        headers=auth(patient_token),
    )
    assert len(fetched_med.get_json()["medication"]["attachments"]) == 1

    # Upload a private report photo hidden from caregivers
    rep_upload = upload_client.post(
        "/api/uploads",
        data={
            "patient_id": patient_id,
            "category": "report",
            "file": (BytesIO(b"fake-jpg-bytes"), "xray_scan.jpg"),
        },
        content_type="multipart/form-data",
        headers=auth(patient_token),
    )
    assert rep_upload.status_code == 201
    rep_att = rep_upload.get_json()["attachment"]

    rep_resp = upload_client.post(
        "/api/reports",
        json={
            "patient_id": patient_id,
            "title": "Chest X-Ray Photo",
            "report_type": "imaging",
            "summary": "Imaging scan kept private from family caregivers.",
            "caregiver_visible": False,
            "attachments": [rep_att],
        },
        headers=auth(patient_token),
    )
    assert rep_resp.status_code == 201, rep_resp.get_json()

    # Caregiver can download the medication photo, but is denied the private report photo
    assert (
        upload_client.get(med_att["url"], headers=auth(cg_token)).status_code == 200
    )
    assert (
        upload_client.get(rep_att["url"], headers=auth(cg_token)).status_code == 403
    )

    # Doctor can download the private report photo directly without prior approval
    dr_dl = upload_client.get(rep_att["url"], headers=auth(dr_token))
    assert dr_dl.status_code == 200
    assert dr_dl.data == b"fake-jpg-bytes"


def test_upload_rejects_disallowed_extension(upload_client):
    patient_token, patient_id = patient_session(upload_client, "bad-up@example.test")
    resp = upload_client.post(
        "/api/uploads",
        data={
            "patient_id": patient_id,
            "file": (BytesIO(b"echo bad"), "script.exe"),
        },
        content_type="multipart/form-data",
        headers=auth(patient_token),
    )
    assert resp.status_code == 400


def test_assistant_chatbot_answers_meds_and_enforces_safety(upload_client):
    patient_token, patient_id = patient_session(upload_client, "bot-pat@example.test")
    upload_client.post(
        "/api/medications",
        json={
            "patient_id": patient_id,
            "name": "Lisinopril",
            "dosage_text": "10mg",
            "schedule_times": ["09:00"],
            "start_date": "2026-12-01",
            "timezone": "UTC",
        },
        headers=auth(patient_token),
    )

    med_q = upload_client.post(
        "/api/assistant/chat",
        json={"message": "Show my active medications"},
        headers=auth(patient_token),
    )
    assert med_q.status_code == 200
    assert "Lisinopril" in med_q.get_json()["reply"]

    access_q = upload_client.post(
        "/api/assistant/chat",
        json={"message": "How does doctor access work?"},
        headers=auth(patient_token),
    )
    assert access_q.status_code == 200
    assert "Doctors always have direct clinical access" in access_q.get_json()["reply"]

    # Safety boundary: never diagnose or recommend doses
    unsafe_q = upload_client.post(
        "/api/assistant/chat",
        json={"message": "Can you diagnose my chest pain and change my dose?"},
        headers=auth(patient_token),
    )
    assert unsafe_q.status_code == 200
    assert "cannot provide medical diagnoses" in unsafe_q.get_json()["reply"]

