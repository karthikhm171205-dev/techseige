"""CareBridge Care Assistant Chatbot Blueprint.

Provides a care-coordination assistant endpoint that answers questions using
only the authenticated user's authorized records and portal navigation help.
Strictly respects CareBridge's healthcare safety boundary: never diagnoses,
triages emergencies, prescribes treatments, or recommends dosage changes.
"""

from flask import Blueprint, jsonify, request

from api.common import bad_request, body, forbidden, missing_fields, unauthorized
from care_workflow.reminders import generate_notifications
from repo import get_db, resolve_patient_scope, utcnow
from security import auth_required, current_user

assistant_bp = Blueprint("assistant", __name__)

SAFETY_DISCLAIMER = (
    "CareBridge Assistant helps you organize care records and navigate the portal. "
    "It does not provide medical diagnosis, triage, or dosage recommendations."
)

CLINICAL_ADVICE_KEYWORDS = (
    "diagnose",
    "diagnosis",
    "what disease",
    "do i have",
    "chest pain",
    "heart attack",
    "stroke",
    "bleeding",
    "emergency",
    "prescribe",
    "recommend a dose",
    "change my dose",
    "double my dose",
    "stop taking",
    "should i take",
    "treatment plan",
    "cure",
)


def _contains_any(text: str, keywords) -> bool:
    return any(word in text for word in keywords)


@assistant_bp.route("/chat", methods=["POST"], strict_slashes=False)
@auth_required
def chat():
    """Respond to user questions using authorized CareBridge care records."""
    user = current_user()
    if user is None:
        return unauthorized()
    data = body()
    if data is None:
        return bad_request("JSON body required")
    error = missing_fields(data, ("message",))
    if error:
        return error

    raw_message = str(data["message"]).strip()
    if not raw_message:
        return bad_request("message must not be empty")
    text = raw_message.lower()

    requested_patient = data.get("patient_id") or request.args.get("patient_id")
    ids = resolve_patient_scope(user, requested_patient)
    if ids is None:
        return forbidden()

    role = user.get("role", "patient")
    db = get_db()

    # 1. Healthcare safety boundary check
    if _contains_any(text, CLINICAL_ADVICE_KEYWORDS):
        return jsonify(
            {
                "reply": (
                    "I cannot provide medical diagnoses, symptom triage, prescriptions, or "
                    "dosage advice. If you are experiencing urgent symptoms, please contact "
                    "emergency services or your healthcare provider right away. I can help you "
                    "view your clinician-recorded schedules, reports, or upcoming appointments."
                ),
                "actions": [
                    {"label": "View Medical Reports", "path": "/reports"},
                    {"label": "View Appointments", "path": "/appointments"},
                ],
                "suggestions": [
                    "Show my active medications",
                    "Check overdue reminders",
                    "How does doctor access work?",
                ],
                "safety_note": SAFETY_DISCLAIMER,
            }
        ), 200

    # 2. Live reminders / overdue alerts
    if _contains_any(text, ("remind", "overdue", "due", "alert", "notification", "today")):
        now = utcnow()
        reminders = []
        for pid in ids:
            reminders.extend(
                generate_notifications(
                    {
                        "medications": list(db.medications.find({"patient_user_id": pid})),
                        "appointments": list(db.appointments.find({"patient_user_id": pid})),
                        "follow_ups": list(db.follow_ups.find({"patient_user_id": pid})),
                    },
                    now,
                )
            )
        if not reminders:
            reply = (
                "You have no upcoming, due, or overdue reminders in the next 24 hours."
            )
        else:
            overdue_n = sum(1 for r in reminders if r["type"] == "overdue")
            due_n = sum(1 for r in reminders if r["type"] == "due")
            upcoming_n = sum(1 for r in reminders if r["type"] == "upcoming")
            preview = "; ".join(
                f"[{r['type'].upper()}] {r['title']}" for r in reminders[:4]
            )
            reply = (
                f"Found {len(reminders)} reminder(s): {overdue_n} overdue, {due_n} due, "
                f"{upcoming_n} upcoming. Top items: {preview}."
            )
        return jsonify(
            {
                "reply": reply,
                "actions": [{"label": "Open Notifications", "path": "/notifications"}],
                "suggestions": [
                    "Show active medications",
                    "List upcoming appointments",
                    "How do I upload a report photo?",
                ],
                "safety_note": SAFETY_DISCLAIMER,
            }
        ), 200

    # 3. Medications
    if _contains_any(text, ("medication", "meds", "medicine", "pill", "tablet", "dose")):
        meds = list(
            db.medications.find({"patient_user_id": {"$in": ids}, "status": "active"})
        )
        if not meds:
            reply = (
                "No active medication schedules were found for the selected patient(s). "
                "You can add a medication and upload a photo of the bottle or prescription on the Medications page."
            )
        else:
            summary = "; ".join(
                f"{m['name']} ({m['dosage_text']} at {', '.join(m.get('schedule_times', []))})"
                for m in meds[:5]
            )
            reply = f"Active medication schedules ({len(meds)}): {summary}."
        return jsonify(
            {
                "reply": reply,
                "actions": [{"label": "Open Medications", "path": "/medications"}],
                "suggestions": [
                    "Check overdue reminders",
                    "How do I upload a medication photo?",
                ],
                "safety_note": SAFETY_DISCLAIMER,
            }
        ), 200

    # 4. Appointments
    if _contains_any(text, ("appointment", "visit", "clinic", "checkup", "schedule")):
        appts = list(
            db.appointments.find(
                {"patient_user_id": {"$in": ids}, "status": "scheduled"}
            ).sort("scheduled_at", 1)
        )
        if not appts:
            reply = "There are no scheduled upcoming appointments at the moment."
        else:
            summary = "; ".join(
                f"{a['title']} ({a['scheduled_at'].strftime('%Y-%m-%d %H:%M UTC')})"
                for a in appts[:4]
            )
            reply = f"Scheduled appointments ({len(appts)}): {summary}."
        return jsonify(
            {
                "reply": reply,
                "actions": [{"label": "Open Appointments", "path": "/appointments"}],
                "suggestions": [
                    "Show care plans & follow-ups",
                    "Check overdue reminders",
                ],
                "safety_note": SAFETY_DISCLAIMER,
            }
        ), 200

    # 5. Photo uploads & medical reports
    if _contains_any(
        text,
        ("report", "upload", "photo", "image", "picture", "scan", "lab", "pdf", "x-ray", "xray"),
    ):
        query: dict = {"patient_user_id": {"$in": ids}}
        if role == "caregiver":
            query["caregiver_visible"] = {"$ne": False}
        reports = list(db.reports.find(query).sort("recorded_at", -1))
        with_photos = sum(1 for r in reports if r.get("attachments"))
        reply = (
            f"There are {len(reports)} accessible medical report(s) ({with_photos} with attached photos/files). "
            "To upload a photo of a lab report, prescription, or medication bottle, open Medical Reports or Medications "
            "and drag or select an image/PDF (PNG, JPG, WEBP, GIF, PDF up to 5 MB) in the Photo Upload box."
        )
        return jsonify(
            {
                "reply": reply,
                "actions": [
                    {"label": "Upload Report Photo", "path": "/reports"},
                    {"label": "Upload Medication Photo", "path": "/medications"},
                ],
                "suggestions": [
                    "How does doctor access work?",
                    "Who can see hidden reports?",
                ],
                "safety_note": SAFETY_DISCLAIMER,
            }
        ), 200

    # 6. Doctor direct access, caregiver permissions, privacy & audit
    if _contains_any(
        text,
        ("doctor", "caregiver", "access", "permission", "approve", "revoke", "hide", "private", "audit"),
    ):
        if role == "patient":
            active_links = db.caregiver_links.count_documents(
                {"patient_user_id": user["_id"], "status": "active"}
            )
            audit_count = db.access_logs.count_documents(
                {"patient_user_id": user["_id"], "access_mode": "direct_doctor_override"}
            )
            reply = (
                f"You currently have {active_links} approved caregiver(s) and {audit_count} logged direct doctor view(s). "
                "Caregivers can only see your records while approved—and cannot see reports marked private from caregivers. "
                "Doctors always have direct clinical access without prior approval so critical health details are never hidden."
            )
            actions = [
                {"label": "Manage Caregivers", "path": "/caregivers"},
                {"label": "Reports & Audit Log", "path": "/reports"},
            ]
        elif role == "doctor":
            reply = (
                f"As a Doctor, you have direct clinical access to {len(ids)} patient account(s) "
                "and all their medical reports without waiting for patient approval, including reports hidden from caregivers. "
                "Your direct views are recorded in the Clinical Audit Log."
            )
            actions = [
                {"label": "Patient Directory", "path": "/dashboard"},
                {"label": "Inspect Reports", "path": "/reports"},
            ]
        else:
            reply = (
                f"As a Caregiver, you currently have explicit approval for {len(ids)} patient(s). "
                "You can view shared reports, medications, appointments, and care plans for approved patients, "
                "while reports marked private by a patient remain visible only to the patient and doctors."
            )
            actions = [
                {"label": "View Approved Reports", "path": "/reports"},
                {"label": "Open Dashboard", "path": "/dashboard"},
            ]
        return jsonify(
            {
                "reply": reply,
                "actions": actions,
                "suggestions": [
                    "Check overdue reminders",
                    "How do I upload a report photo?",
                ],
                "safety_note": SAFETY_DISCLAIMER,
            }
        ), 200

    # 7. Care plans & follow-ups
    if _contains_any(text, ("care plan", "plan", "follow", "task", "recovery")):
        plans = list(db.care_plans.find({"patient_user_id": {"$in": ids}, "status": "active"}))
        pending_fu = db.follow_ups.count_documents(
            {"patient_user_id": {"$in": ids}, "status": "pending"}
        )
        reply = (
            f"There are {len(plans)} active care plan(s) and {pending_fu} pending follow-up task(s)."
        )
        return jsonify(
            {
                "reply": reply,
                "actions": [{"label": "Open Care Plans", "path": "/care-plans"}],
                "suggestions": [
                    "Show active medications",
                    "Check overdue reminders",
                ],
                "safety_note": SAFETY_DISCLAIMER,
            }
        ), 200

    # 8. General greeting / fallback help
    name = user.get("full_name") or "there"
    return jsonify(
        {
            "reply": (
                f"Hello {name}! I'm your CareBridge Hospital Assistant (signed in as {role}). "
                "I can check your active medications, upcoming appointments, overdue reminders, "
                "report photo uploads, or explain caregiver and doctor access permissions."
            ),
            "actions": [
                {"label": "Medical Reports", "path": "/reports"},
                {"label": "Medications", "path": "/medications"},
                {"label": "Notifications", "path": "/notifications"},
            ],
            "suggestions": [
                "Show my active medications",
                "Check overdue reminders",
                "How do I upload a report photo?",
                "How does doctor access work?",
            ],
            "safety_note": SAFETY_DISCLAIMER,
        }
    ), 200

