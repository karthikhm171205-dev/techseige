"""API tests for the CareBridge REST resources (BE-09).

Each test runs against an isolated in-memory MongoDB (mongomock) injected via
``app.config['DB']``.
"""

PASSWORD = "SyntheticPass123!"
PROFILE = {
    "full_name": "Synthetic Patient",
    "date_of_birth": "1990-01-01",
    "allergies": ["penicillin"],
}


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def register(client, email, role="patient", name="Synthetic User"):
    response = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": PASSWORD, "role": role},
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["user_id"]


def login(client, email):
    response = client.post(
        "/api/auth/login", json={"email": email, "password": PASSWORD}
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["token"]


def patient_session(client, email):
    user_id = register(client, email, "patient")
    token = login(client, email)
    created = client.post("/api/patients", json=PROFILE, headers=auth(token))
    assert created.status_code == 201, created.get_json()
    return token, user_id


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_register_login_and_me(client):
    user_id = register(client, "me@example.test", "patient", "Me")
    token = login(client, "me@example.test")

    response = client.get("/api/auth/me", headers=auth(token))
    assert response.status_code == 200
    user = response.get_json()["user"]
    assert user["id"] == user_id
    assert user["email"] == "me@example.test"
    assert user["role"] == "patient"


def test_register_duplicate_email_conflicts(client):
    register(client, "dupe@example.test")
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Dupe",
            "email": "dupe@example.test",
            "password": PASSWORD,
            "role": "patient",
        },
    )
    assert response.status_code == 409
    assert response.get_json()["error"] == "conflict"


def test_login_rejects_invalid_credentials(client):
    register(client, "bad@example.test")
    response = client.post(
        "/api/auth/login",
        json={"email": "bad@example.test", "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.get_json()["error"] == "unauthorized"


def test_protected_routes_require_token(client):
    response = client.get("/api/patients")
    assert response.status_code == 401
    assert response.get_json()["error"] == "unauthorized"


def test_patient_profile_create_read_update_and_isolation(client):
    token, patient_id = patient_session(client, "pat@example.test")

    response = client.get(f"/api/patients/{patient_id}", headers=auth(token))
    assert response.status_code == 200
    assert response.get_json()["patient"]["full_name"] == PROFILE["full_name"]

    response = client.put(
        f"/api/patients/{patient_id}",
        json={"full_name": "Updated Name", "phone": "555-0100"},
        headers=auth(token),
    )
    assert response.status_code == 200

    response = client.get(f"/api/patients/{patient_id}", headers=auth(token))
    patient = response.get_json()["patient"]
    assert patient["full_name"] == "Updated Name"
    assert patient["phone"] == "555-0100"

    other_token, _ = patient_session(client, "other@example.test")
    response = client.get(f"/api/patients/{patient_id}", headers=auth(other_token))
    assert response.status_code == 403


def test_caregiver_access_and_revoke(client):
    patient_token, patient_id = patient_session(client, "care-patient@example.test")
    caregiver_id = register(client, "caregiver@example.test", "caregiver")
    caregiver_token = login(client, "caregiver@example.test")

    denied = client.get(f"/api/patients/{patient_id}", headers=auth(caregiver_token))
    assert denied.status_code == 403

    assigned = client.post(
        "/api/caregivers",
        json={"caregiver_id": caregiver_id},
        headers=auth(patient_token),
    )
    assert assigned.status_code == 201

    allowed = client.get(f"/api/patients/{patient_id}", headers=auth(caregiver_token))
    assert allowed.status_code == 200

    revoked = client.post(
        "/api/caregivers/revoke",
        json={"caregiver_id": caregiver_id},
        headers=auth(patient_token),
    )
    assert revoked.status_code == 200

    denied_again = client.get(
        f"/api/patients/{patient_id}", headers=auth(caregiver_token)
    )
    assert denied_again.status_code == 403


def test_caregiver_cannot_authorize_caregiver(client):
    register(client, "c1@example.test", "caregiver")
    token = login(client, "c1@example.test")
    response = client.post(
        "/api/caregivers",
        json={"caregiver_id": "000000000000000000000000"},
        headers=auth(token),
    )
    assert response.status_code == 403


def test_medication_crud_and_patient_isolation(client):
    token, patient_id = patient_session(client, "med@example.test")

    created = client.post(
        "/api/medications",
        json={
            "patient_id": patient_id,
            "name": "Aspirin",
            "dosage_text": "100mg",
            "schedule_times": ["08:00", "20:00"],
            "start_date": "2026-12-01",
            "timezone": "UTC",
        },
        headers=auth(token),
    )
    assert created.status_code == 201, created.get_json()
    medication_id = created.get_json()["medication_id"]

    listed = client.get(
        f"/api/medications?patient_id={patient_id}", headers=auth(token)
    )
    assert listed.status_code == 200
    assert listed.get_json()["count"] == 1

    updated = client.put(
        f"/api/medications/{medication_id}",
        json={"dosage_text": "200mg", "schedule_times": ["09:00"]},
        headers=auth(token),
    )
    assert updated.status_code == 200

    fetched = client.get(f"/api/medications/{medication_id}", headers=auth(token))
    medication = fetched.get_json()["medication"]
    assert medication["dosage_text"] == "200mg"
    assert medication["schedule_times"] == ["09:00"]

    other_token, _ = patient_session(client, "med-other@example.test")
    forbidden = client.get(
        f"/api/medications/{medication_id}", headers=auth(other_token)
    )
    assert forbidden.status_code == 403

    deleted = client.delete(f"/api/medications/{medication_id}", headers=auth(token))
    assert deleted.status_code == 200
    missing = client.get(f"/api/medications/{medication_id}", headers=auth(token))
    assert missing.status_code == 404


def test_appointment_create_cancel(client):
    token, patient_id = patient_session(client, "appt@example.test")

    created = client.post(
        "/api/appointments",
        json={
            "patient_id": patient_id,
            "title": "Cardiology follow-up",
            "scheduled_at": "2026-12-10T09:00:00Z",
            "timezone": "America/New_York",
            "duration_minutes": 30,
        },
        headers=auth(token),
    )
    assert created.status_code == 201, created.get_json()
    appointment_id = created.get_json()["appointment_id"]

    fetched = client.get(
        f"/api/appointments/{appointment_id}", headers=auth(token)
    )
    assert fetched.get_json()["appointment"]["status"] == "scheduled"

    cancelled = client.delete(
        f"/api/appointments/{appointment_id}", headers=auth(token)
    )
    assert cancelled.status_code == 200

    fetched = client.get(
        f"/api/appointments/{appointment_id}", headers=auth(token)
    )
    appointment = fetched.get_json()["appointment"]
    assert appointment["status"] == "cancelled"
    assert appointment["cancelled_at"] is not None


def test_care_plan_follow_up_transitions(client):
    token, patient_id = patient_session(client, "plan@example.test")

    created = client.post(
        "/api/care-plans",
        json={
            "patient_id": patient_id,
            "title": "Recovery plan",
            "description": "Post-surgery recovery",
            "follow_up_tasks": [
                {
                    "title": "Daily walk",
                    "due_at": "2026-12-11T09:00:00Z",
                    "timezone": "UTC",
                }
            ],
        },
        headers=auth(token),
    )
    assert created.status_code == 201, created.get_json()
    plan_id = created.get_json()["care_plan_id"]
    follow_up_id = created.get_json()["follow_up_ids"][0]

    blocked = client.put(
        f"/api/care-plans/{plan_id}",
        json={"status": "completed"},
        headers=auth(token),
    )
    assert blocked.status_code == 409

    completed = client.put(
        f"/api/care-plans/{plan_id}",
        json={"follow_up_tasks": [{"id": follow_up_id, "status": "completed"}]},
        headers=auth(token),
    )
    assert completed.status_code == 200

    finished = client.put(
        f"/api/care-plans/{plan_id}",
        json={"status": "completed"},
        headers=auth(token),
    )
    assert finished.status_code == 200

    fetched = client.get(f"/api/care-plans/{plan_id}", headers=auth(token))
    body = fetched.get_json()
    assert body["care_plan"]["status"] == "completed"
    assert body["follow_ups"][0]["status"] == "completed"
    assert body["follow_ups"][0]["completed_at"] is not None


def test_notifications_create_list_read_and_dismiss(client):
    token, _ = patient_session(client, "note@example.test")

    created = client.post(
        "/api/notifications",
        json={
            "type": "medication",
            "title": "Dose reminder",
            "message": "Take the morning dose",
        },
        headers=auth(token),
    )
    assert created.status_code == 201, created.get_json()
    notification_id = created.get_json()["notification_id"]

    listed = client.get("/api/notifications", headers=auth(token))
    assert listed.status_code == 200
    assert listed.get_json()["count"] == 1

    marked = client.put(
        f"/api/notifications/{notification_id}",
        json={"read": True},
        headers=auth(token),
    )
    assert marked.status_code == 200

    fetched = client.get(
        f"/api/notifications/{notification_id}", headers=auth(token)
    )
    notification = fetched.get_json()["notification"]
    assert notification["status"] == "read"
    assert notification["read"] is True

    dismissed = client.delete(
        f"/api/notifications/{notification_id}", headers=auth(token)
    )
    assert dismissed.status_code == 200
    fetched = client.get(
        f"/api/notifications/{notification_id}", headers=auth(token)
    )
    assert fetched.get_json()["notification"]["status"] == "dismissed"


def test_notifications_are_scoped_to_owner(client):
    token, _ = patient_session(client, "note-owner@example.test")
    created = client.post(
        "/api/notifications",
        json={"type": "appointment", "title": "Visit", "message": "Tomorrow"},
        headers=auth(token),
    )
    notification_id = created.get_json()["notification_id"]

    other_token, _ = patient_session(client, "note-other@example.test")
    response = client.get(
        f"/api/notifications/{notification_id}", headers=auth(other_token)
    )
    assert response.status_code == 403


def test_validation_errors_are_consistent(client):
    token, patient_id = patient_session(client, "valid@example.test")

    unknown = client.post(
        "/api/medications",
        json={
            "patient_id": patient_id,
            "name": "Aspirin",
            "dosage_text": "100mg",
            "schedule_times": ["08:00"],
            "start_date": "2026-12-01",
            "timezone": "UTC",
            "invented_field": True,
        },
        headers=auth(token),
    )
    assert unknown.status_code == 400
    assert unknown.get_json()["error"] == "bad_request"

    missing = client.post(
        "/api/medications",
        json={"patient_id": patient_id, "name": "Aspirin"},
        headers=auth(token),
    )
    assert missing.status_code == 400
    assert missing.get_json()["error"] == "bad_request"

    bad_timezone = client.post(
        "/api/medications",
        json={
            "patient_id": patient_id,
            "name": "Aspirin",
            "dosage_text": "100mg",
            "schedule_times": ["08:00"],
            "start_date": "2026-12-01",
            "timezone": "Mars/Olympus",
        },
        headers=auth(token),
    )
    assert bad_timezone.status_code == 400


def test_unknown_resource_returns_not_found(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.get_json()["error"] == "not_found"


def test_missing_mongo_uri_returns_service_unavailable(monkeypatch):
    from app import create_app
    from database.connection import reset_connection

    monkeypatch.delenv("MONGO_URI", raising=False)
    monkeypatch.delenv("MONGODB_URI", raising=False)
    monkeypatch.delenv("BLOB_READ_WRITE_TOKEN", raising=False)
    reset_connection()
    try:
        app = create_app({"TESTING": True})
        test_client = app.test_client()
        response = test_client.post(
            "/api/auth/login",
            json={"email": "user@example.test", "password": "password123"},
        )
        assert response.status_code == 503
        assert response.get_json()["error"] == "database_unavailable"
    finally:
        reset_connection()


def test_vercel_blob_fallback_persists_register_and_login_across_cold_starts(
    monkeypatch,
):
    from types import SimpleNamespace
    from vercel.blob import BlobNotFoundError

    from app import create_app
    from database import blob_store
    from database.connection import reset_connection

    storage = {}

    def fake_query_blobs(*, prefix=None, page_size=None, cursor=None):
        matches = []
        for path in sorted(storage):
            if prefix is None or path.startswith(prefix):
                matches.append(
                    SimpleNamespace(
                        pathname=path,
                        url=f"https://blob.test/{path}",
                        download_url=f"https://blob.test/{path}",
                        size=len(storage[path]),
                        uploaded_at=None,
                        etag="etag",
                    )
                )
        return iter(matches)

    def fake_get_blob(url_or_pathname, *, access):
        assert access == "private"
        key = url_or_pathname.removeprefix("https://blob.test/")
        if key not in storage:
            raise BlobNotFoundError("not found")
        return SimpleNamespace(body=storage[key])

    def fake_put_blob(
        pathname,
        body,
        *,
        access,
        content_type=None,
        allow_overwrite=False,
        cache_control_max_age=None,
    ):
        assert access == "private"
        storage[pathname] = bytes(body)
        return SimpleNamespace(url=f"https://blob.test/{pathname}")

    def fake_delete_blob(urls_or_paths, *, if_match=None):
        items = [urls_or_paths] if isinstance(urls_or_paths, str) else list(urls_or_paths)
        for item in items:
            storage.pop(item.removeprefix("https://blob.test/"), None)

    monkeypatch.delenv("MONGO_URI", raising=False)
    monkeypatch.delenv("MONGODB_URI", raising=False)
    monkeypatch.setenv("BLOB_READ_WRITE_TOKEN", "vercel_blob_rw_test_token")
    monkeypatch.setattr(blob_store.blob_sync, "query_blobs", fake_query_blobs)
    monkeypatch.setattr(blob_store.blob_sync, "get_blob", fake_get_blob)
    monkeypatch.setattr(blob_store.blob_sync, "put_blob", fake_put_blob)
    monkeypatch.setattr(blob_store.blob_sync, "delete_blob", fake_delete_blob)

    reset_connection()
    try:
        app1 = create_app({"TESTING": True})
        c1 = app1.test_client()
        reg = c1.post(
            "/api/auth/register",
            json={
                "name": "Asha Devi",
                "email": "asha.blob@example.test",
                "password": "password123",
                "role": "patient",
            },
        )
        assert reg.status_code == 201, reg.get_json()
        assert any(
            k.startswith(blob_store.DB_SNAPSHOT_PREFIX) for k in storage
        )

        # Simulate a fresh Vercel serverless cold start with empty RAM
        reset_connection()
        app2 = create_app({"TESTING": True})
        c2 = app2.test_client()
        health = c2.get("/api/health").get_json()
        assert health["database_configured"] is True
        assert health["storage_backend"] == "vercel_blob"

        logged_in = c2.post(
            "/api/auth/login",
            json={"email": "asha.blob@example.test", "password": "password123"},
        )
        assert logged_in.status_code == 200, logged_in.get_json()
        assert logged_in.get_json()["token"]
    finally:
        reset_connection()
