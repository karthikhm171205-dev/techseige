"""Tests for CareBridge rural and government hospital features."""

from tests.test_api import auth, login, patient_session, register


def test_rural_health_card_and_phc_fields(client):
    patient_token, patient_id = patient_session(client, "rural-pat@example.test")

    updated = client.put(
        f"/api/patients/{patient_id}",
        json={
            "village_town": "Kanakapura",
            "district": "Ramanagara",
            "phc_name": "Kanakapura Govt PHC",
            "preferred_language": "kn",
        },
        headers=auth(patient_token),
    )
    assert updated.status_code == 200

    fetched = client.get(f"/api/patients/{patient_id}", headers=auth(patient_token))
    assert fetched.status_code == 200
    patient = fetched.get_json()["patient"]
    assert patient["health_card_id"].startswith("CB-")
    assert patient["village_town"] == "Kanakapura"
    assert patient["district"] == "Ramanagara"
    assert patient["phc_name"] == "Kanakapura Govt PHC"
    assert patient["preferred_language"] == "kn"

    # Doctor searches directory by Rural Health Card ID and village/PHC
    register(client, "rural-dr@example.test", "doctor", "Dr. PHC")
    doctor_token = login(client, "rural-dr@example.test")

    by_card = client.get(
        f"/api/patients/directory?q={patient['health_card_id']}",
        headers=auth(doctor_token),
    )
    assert by_card.status_code == 200
    assert by_card.get_json()["count"] == 1
    assert by_card.get_json()["patients"][0]["village_town"] == "Kanakapura"

    by_phc = client.get(
        "/api/patients/directory?q=Kanakapura", headers=auth(doctor_token)
    )
    assert by_phc.status_code == 200
    assert by_phc.get_json()["count"] == 1


def test_consolidated_summary_respects_caregiver_privacy_and_doctor_direct_access(client):
    patient_token, patient_id = patient_session(client, "sum-pat@example.test")
    cg_id = register(client, "sum-cg@example.test", "caregiver", "ASHA Worker")
    cg_token = login(client, "sum-cg@example.test")
    register(client, "sum-dr@example.test", "doctor", "Dr. District")
    dr_token = login(client, "sum-dr@example.test")

    assert (
        client.post(
            "/api/caregivers",
            json={"caregiver_id": cg_id},
            headers=auth(patient_token),
        ).status_code
        == 201
    )

    assert (
        client.post(
            "/api/reports",
            json={
                "title": "Shared Fever Note",
                "report_type": "vitals",
                "summary": "Standard clinic temperature log.",
                "caregiver_visible": True,
            },
            headers=auth(patient_token),
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/reports",
            json={
                "title": "Private Mental Health Note",
                "report_type": "clinical_note",
                "summary": "Sensitive consultation withheld from family caregiver.",
                "caregiver_visible": False,
            },
            headers=auth(patient_token),
        ).status_code
        == 201
    )

    cg_summary = client.get(
        f"/api/patients/{patient_id}/summary", headers=auth(cg_token)
    )
    assert cg_summary.status_code == 200
    assert len(cg_summary.get_json()["reports"]) == 1

    dr_summary = client.get(
        f"/api/patients/{patient_id}/summary", headers=auth(dr_token)
    )
    assert dr_summary.status_code == 200
    assert len(dr_summary.get_json()["reports"]) == 2
    assert dr_summary.get_json()["patient"]["health_card_id"].startswith("CB-")


def test_assistant_answers_rural_health_card_query(client):
    patient_token, _ = patient_session(client, "rural-bot@example.test")
    resp = client.post(
        "/api/assistant/chat",
        json={"message": "Show my rural health card and offline support"},
        headers=auth(patient_token),
    )
    assert resp.status_code == 200
    assert "CB-" in resp.get_json()["reply"]
    assert "offline" in resp.get_json()["reply"].lower()

    hi_greet = client.post(
        "/api/assistant/chat",
        json={"message": "hello", "language": "te"},
        headers=auth(patient_token),
    )
    assert hi_greet.status_code == 200
    assert "నమస్కారం" in hi_greet.get_json()["reply"]

