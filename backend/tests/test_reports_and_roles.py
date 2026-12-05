"""Tests for DB-04..DB-07 RBAC, caregiver approval/revocation, and doctor direct access to reports."""

from tests.test_api import PROFILE, auth, login, patient_session, register


def test_caregiver_link_and_revoke_by_email(client):
    patient_token, patient_id = patient_session(client, "pat-email@example.test")
    caregiver_id = register(client, "cg-email@example.test", "caregiver", "Caregiver One")
    caregiver_token = login(client, "cg-email@example.test")

    assert client.get(f"/api/patients/{patient_id}", headers=auth(caregiver_token)).status_code == 403

    assigned = client.post(
        "/api/caregivers",
        json={"caregiver_email": "cg-email@example.test"},
        headers=auth(patient_token),
    )
    assert assigned.status_code == 201
    assert assigned.get_json()["caregiver_id"] == caregiver_id

    listed = client.get("/api/caregivers", headers=auth(patient_token))
    assert listed.status_code == 200
    assert listed.get_json()["count"] == 1
    assert listed.get_json()["caregivers"][0]["email"] == "cg-email@example.test"

    assert client.get(f"/api/patients/{patient_id}", headers=auth(caregiver_token)).status_code == 200

    revoked = client.post(
        "/api/caregivers/revoke",
        json={"caregiver_email": "cg-email@example.test"},
        headers=auth(patient_token),
    )
    assert revoked.status_code == 200
    assert client.get(f"/api/patients/{patient_id}", headers=auth(caregiver_token)).status_code == 403


def test_doctor_gets_direct_access_without_patient_permission_and_sees_hidden_reports(client):
    patient_token, patient_id = patient_session(client, "pat-secret@example.test")
    caregiver_id = register(client, "cg-secret@example.test", "caregiver", "Linked Caregiver")
    caregiver_token = login(client, "cg-secret@example.test")
    doctor_id = register(client, "dr-house@example.test", "doctor", "Dr. Synthetic")
    doctor_token = login(client, "dr-house@example.test")

    # Patient approves the caregiver (but does NOT approve the doctor anywhere)
    assert (
        client.post(
            "/api/caregivers",
            json={"caregiver_id": caregiver_id},
            headers=auth(patient_token),
        ).status_code
        == 201
    )

    # Patient creates one caregiver-visible report and one report restricted from caregivers
    visible_resp = client.post(
        "/api/reports",
        json={
            "title": "Routine Blood Panel",
            "report_type": "lab",
            "summary": "Standard annual blood counts within expected range.",
            "caregiver_visible": True,
        },
        headers=auth(patient_token),
    )
    assert visible_resp.status_code == 201, visible_resp.get_json()
    visible_report_id = visible_resp.get_json()["report_id"]

    restricted_resp = client.post(
        "/api/reports",
        json={
            "title": "Confidential Cardiac Consult",
            "report_type": "clinical_note",
            "summary": "Patient experienced chest tightness; withheld from family caregiver.",
            "hide_from_caregivers": True,
        },
        headers=auth(patient_token),
    )
    assert restricted_resp.status_code == 201, restricted_resp.get_json()
    restricted_report_id = restricted_resp.get_json()["report_id"]

    # Caregiver sees ONLY the caregiver-visible report and is denied the restricted one
    cg_list = client.get(f"/api/reports?patient_id={patient_id}", headers=auth(caregiver_token))
    assert cg_list.status_code == 200
    assert cg_list.get_json()["count"] == 1
    assert cg_list.get_json()["reports"][0]["id"] == visible_report_id

    cg_hidden = client.get(
        f"/api/reports/{restricted_report_id}", headers=auth(caregiver_token)
    )
    assert cg_hidden.status_code == 403

    # Caregiver cannot alter visibility or delete reports
    assert (
        client.put(
            f"/api/reports/{visible_report_id}",
            json={"caregiver_visible": False},
            headers=auth(caregiver_token),
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/reports/{visible_report_id}", headers=auth(caregiver_token)
        ).status_code
        == 403
    )

    # Doctor gets direct access WITHOUT patient permission:
    # 1. Directory lists the patient
    directory = client.get("/api/patients/directory", headers=auth(doctor_token))
    assert directory.status_code == 200
    assert any(p["patient_id"] == patient_id for p in directory.get_json()["patients"])

    # 2. Doctor reads patient profile directly
    profile = client.get(f"/api/patients/{patient_id}", headers=auth(doctor_token))
    assert profile.status_code == 200
    assert profile.get_json()["patient"]["full_name"] == PROFILE["full_name"]

    # 3. Doctor reads ALL reports including the one restricted from caregivers
    dr_list = client.get(f"/api/reports?patient_id={patient_id}", headers=auth(doctor_token))
    assert dr_list.status_code == 200
    assert dr_list.get_json()["access_mode"] == "direct_doctor_override"
    assert dr_list.get_json()["count"] == 2

    dr_restricted = client.get(
        f"/api/reports/{restricted_report_id}", headers=auth(doctor_token)
    )
    assert dr_restricted.status_code == 200
    assert dr_restricted.get_json()["report"]["caregiver_visible"] is False

    # 4. Doctor can also create a clinical report directly for the patient
    dr_create = client.post(
        "/api/reports",
        json={
            "patient_id": patient_id,
            "title": "Follow-up Clinical Note",
            "report_type": "clinical_note",
            "summary": "Reviewed prior restricted cardiac consult with patient.",
            "clinician_name": "Dr. Synthetic",
        },
        headers=auth(doctor_token),
    )
    assert dr_create.status_code == 201

    # 5. Access audit logs record doctor direct override and are visible to patient & doctor (not caregiver)
    logs_patient = client.get("/api/reports/access-logs", headers=auth(patient_token))
    assert logs_patient.status_code == 200
    logs = logs_patient.get_json()["access_logs"]
    assert len(logs) >= 3
    assert all(entry["accessor_id"] == doctor_id for entry in logs)
    assert all(entry["access_mode"] == "direct_doctor_override" for entry in logs)

    assert client.get("/api/reports/access-logs", headers=auth(caregiver_token)).status_code == 403


def test_doctor_cannot_manage_caregiver_links_or_patient_directory_by_non_doctor(client):
    patient_token, _ = patient_session(client, "pat-rbac@example.test")
    register(client, "dr-rbac@example.test", "doctor")
    doctor_token = login(client, "dr-rbac@example.test")

    # Only patients manage caregiver links
    assert (
        client.post(
            "/api/caregivers",
            json={"caregiver_email": "missing@example.test"},
            headers=auth(doctor_token),
        ).status_code
        == 403
    )

    # Patients & caregivers cannot view doctor-only patient directory
    assert (
        client.get("/api/patients/directory", headers=auth(patient_token)).status_code
        == 403
    )


def test_evaluate_reminders_endpoint(client):
    patient_token, patient_id = patient_session(client, "rem-eval@example.test")
    assert (
        client.post(
            "/api/medications",
            json={
                "patient_id": patient_id,
                "name": "Vitamin D",
                "dosage_text": "1000 IU",
                "schedule_times": ["08:00"],
                "start_date": "2026-12-01",
                "timezone": "UTC",
            },
            headers=auth(patient_token),
        ).status_code
        == 201
    )

    evaluated = client.post(
        "/api/notifications/evaluate",
        json={"patient_id": patient_id, "now": "2026-12-04T10:00:00Z"},
        headers=auth(patient_token),
    )
    assert evaluated.status_code == 200
    body = evaluated.get_json()
    assert body["count"] >= 1
    assert any(item["type"] == "overdue" for item in body["reminders"])


def test_caregiver_lists_approved_patient_and_reports_even_without_patient_profile(client):
    patient_id = register(client, "no-prof-pat@example.test", "patient", "No Profile Patient")
    patient_token = login(client, "no-prof-pat@example.test")
    register(client, "no-prof-cg@example.test", "caregiver", "Caregiver Two")
    caregiver_token = login(client, "no-prof-cg@example.test")

    assert (
        client.post(
            "/api/caregivers",
            json={"caregiver_email": "no-prof-cg@example.test"},
            headers=auth(patient_token),
        ).status_code
        == 201
    )

    rep = client.post(
        "/api/reports",
        json={
            "title": "OPD Prescription Photo",
            "report_type": "clinical_note",
            "summary": "Patient uploaded report before creating patient chart.",
            "caregiver_visible": True,
        },
        headers=auth(patient_token),
    )
    assert rep.status_code == 201

    patients_list = client.get("/api/patients", headers=auth(caregiver_token))
    assert patients_list.status_code == 200
    assert patients_list.get_json()["count"] == 1
    assert patients_list.get_json()["patients"][0]["patient_id"] == patient_id

    reports_list = client.get(
        f"/api/reports?patient_id={patient_id}", headers=auth(caregiver_token)
    )
    assert reports_list.status_code == 200
    assert reports_list.get_json()["count"] == 1
    assert reports_list.get_json()["reports"][0]["title"] == "OPD Prescription Photo"


def test_access_logs_deduplicate_repeated_reads_and_support_unique_grouping(client):
    patient_token, patient_id = patient_session(client, "dedup-pat@example.test")
    register(client, "dedup-dr@example.test", "doctor", "Dr. Unique")
    doctor_token = login(client, "dedup-dr@example.test")

    # Repeated identical reads within 60 seconds should not create duplicate rows
    for _ in range(3):
        assert client.get(f"/api/patients/{patient_id}", headers=auth(doctor_token)).status_code == 200
        assert client.get(f"/api/reports?patient_id={patient_id}", headers=auth(doctor_token)).status_code == 200

    raw_logs = client.get("/api/reports/access-logs", headers=auth(patient_token)).get_json()["access_logs"]
    assert len(raw_logs) == 2

    unique_logs = client.get("/api/reports/access-logs?unique=1", headers=auth(patient_token)).get_json()["access_logs"]
    assert len(unique_logs) == 1
    assert unique_logs[0]["accessor_name"] == "Dr. Unique"
    assert unique_logs[0]["access_count"] == 2

