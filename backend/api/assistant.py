"""CareBridge Care Assistant Chatbot Blueprint.

Provides a care-coordination assistant endpoint that answers questions using
only the authenticated user's authorized records and portal navigation help.
Strictly respects CareBridge's healthcare safety boundary: never diagnoses,
triages emergencies, prescribes treatments, or recommends dosage changes.
"""

from flask import Blueprint, jsonify, request

from api.common import bad_request, body, forbidden, missing_fields, unauthorized
from care_workflow.reminders import generate_notifications
from repo import generate_health_card_id, get_db, resolve_patient_scope, utcnow
from security import auth_required, current_user

assistant_bp = Blueprint("assistant", __name__)

SAFETY_DISCLAIMERS = {
    "en": (
        "CareBridge Assistant helps you organize care records and navigate the portal. "
        "It does not provide medical diagnosis, triage, or dosage recommendations."
    ),
    "hi": "CareBridge सहायक केवल देखभाल रिकॉर्ड और पोर्टल नेविगेशन में मदद करता है। यह निदान या खुराक की सलाह नहीं देता।",
    "kn": "CareBridge ಸಹಾಯಕವು ಆರೈಕೆ ದಾಖಲೆಗಳು ಮತ್ತು ಪೋರ್ಟಲ್ ಮಾರ್ಗದರ್ಶನಕ್ಕೆ ಮಾತ್ರ. ಇದು ವೈದ್ಯಕೀಯ ರೋಗನಿರ್ಣಯ ನೀಡುವುದಿಲ್ಲ.",
    "ta": "CareBridge உதவியாளர் பராமரிப்பு பதிவுகளுக்கு மட்டுமே. இது மருத்துவ நோய் கண்டறிதல் வழங்காது.",
    "te": "CareBridge సహాయకుడు సంరక్షణ రికార్డుల నిర్వహణకు మాత్రమే. ఇది వైద్య నిర్ధారణ ఇవ్వదు.",
    "ml": "CareBridge സഹായി പരിചരണ രേഖകൾക്കായി മാത്രമാണ്. ഇത് വൈദ്യനിർണയം നൽകുന്നില്ല.",
    "mr": "CareBridge सहाय्यक केवळ काळजी नोंदींसाठी आहे. तो वैद्यकीय निदान किंवा डोस सल्ला देत नाही.",
    "bn": "CareBridge সহায়ক শুধুমাত্র যত্নের নথি পরিচালনার জন্য। এটি চিকিৎসা নির্ণয় দেয় না।",
    "gu": "CareBridge સહાયક માત્ર સંભાળ નોંધો માટે છે. તે તબીબી નિદાન આપતો નથી.",
}
SAFETY_DISCLAIMER = SAFETY_DISCLAIMERS["en"]

GREETING_TEMPLATES = {
    "en": "Hello {name}! I'm your CareBridge Hospital Assistant (signed in as {role}). Ask me about active medications, appointments, overdue reminders, photo uploads, Rural Health Cards, or doctor/caregiver access.",
    "hi": "नमस्ते {name}! मैं आपका CareBridge अस्पताल सहायक हूँ ({role})। आप मुझसे दवाइयों, अपॉइंटमेंट, रिमाइंडर, रिपोर्ट फ़ोटो अपलोड या ग्रामीण स्वास्थ्य कार्ड के बारे में पूछ सकते हैं।",
    "kn": "ನಮಸ್ಕಾರ {name}! ನಾನು ನಿಮ್ಮ CareBridge ಆಸ್ಪತ್ರೆ ಸಹಾಯಕ ({role}). ಔಷಧಿಗಳು, ಭೇಟಿಗಳು, ವರದಿ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಅಥವಾ ಗ್ರಾಮೀಣ ಆರೋಗ್ಯ ಕಾರ್ಡ್ ಬಗ್ಗೆ ಕೇಳಿ.",
    "ta": "வணக்கம் {name}! நான் உங்கள் CareBridge மருத்துவமனை உதவியாளர் ({role}). மருந்துகள், சந்திப்புகள், அறிக்கை படம் பதிவேற்றம் அல்லது சுகாதார அட்டை பற்றி கேளுங்கள்.",
    "te": "నమస్కారం {name}! నేను మీ CareBridge ఆసుపత్రి సహాయకుడిని ({role}). మందులు, అపాయింట్‌మెంట్లు, ఫోటో అప్‌లోడ్ లేదా ఆరోగ్య కార్డు గురించి అడగండి.",
    "ml": "നമസ്കാരം {name}! ഞാൻ നിങ്ങളുടെ CareBridge ആശുപത്രി സഹായിയാണ് ({role}). മരുന്നുകൾ, സന്ദർശനങ്ങൾ, ഫോട്ടോ അപ്‌ലോഡ്, ഹെൽത്ത് കാർഡ് എന്നിവയെക്കുറിച്ച് ചോദിക്കാം.",
    "mr": "नमस्कार {name}! मी तुमचा CareBridge रुग्णालय सहाय्यक आहे ({role}). औषधे, भेटी, अहवाल फोटो अपलोड किंवा ग्रामीण आरोग्य कार्डबद्दल विचारा.",
    "bn": "নমস্কার {name}! আমি আপনার CareBridge হাসপাতাল সহায়ক ({role})। ওষুধ, অ্যাপয়েন্টমেন্ট, রিপোর্ট ছবি আপলোড বা গ্রামীণ স্বাস্থ্য কার্ড সম্পর্কে জিজ্ঞাসা করুন।",
    "gu": "નમસ્તે {name}! હું તમારો CareBridge હોસ્પિટલ સહાયક છું ({role}). દવાઓ, મુલાકાતો, રિપોર્ટ ફોટો અપલોડ અથવા ગ્રામીણ હેલ્થ કાર્ડ વિશે પૂછો.",
}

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
    lang = str(data.get("language") or "en").lower()
    safety_note = SAFETY_DISCLAIMERS.get(lang, SAFETY_DISCLAIMER)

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
                "safety_note": safety_note,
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
                "safety_note": safety_note,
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
                "safety_note": safety_note,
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
                "safety_note": safety_note,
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
                "safety_note": safety_note,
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
                "safety_note": safety_note,
            }
        ), 200

    # 7. Rural / Govt Hospital / Health Card / Offline / Language help
    if _contains_any(
        text,
        ("rural", "village", "phc", "government", "govt", "health card", "offline", "language", "hindi", "kannada", "tamil", "voice"),
    ):
        primary_pid = ids[0] if ids else user["_id"]
        profile = db.patients.find_one({"user_id": primary_pid})
        card_id = (
            profile.get("health_card_id") if profile else None
        ) or generate_health_card_id(primary_pid)
        phc = (profile.get("phc_name") if profile else None) or "your nearest Primary Health Centre (PHC) / Govt Hospital"
        reply = (
            f"CareBridge Rural & Government Hospital Support: Patient Health Card ID is {card_id} "
            f"(linked facility: {phc}). Unlike systems requiring Aadhaar OTPs or heavy scanners, "
            "you can upload phone photos of handwritten prescriptions, print a 1-page referral summary, "
            "switch across 9 languages (English, Hindi, Kannada, Tamil, Telugu, Malayalam, Marathi, Bengali, Gujarati) in the top bar, "
            "tap 'Listen' to hear schedules aloud, and view your last synced chart even when offline."
        )
        return jsonify(
            {
                "reply": reply,
                "actions": [
                    {"label": "Rural Health Card & Chart", "path": "/profile"},
                    {"label": "Upload Report Photo", "path": "/reports"},
                ],
                "suggestions": [
                    "Show my active medications",
                    "How does doctor access work?",
                ],
                "safety_note": safety_note,
            }
        ), 200

    # 8. Care plans & follow-ups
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
                "safety_note": safety_note,
            }
        ), 200

    # 9. General greeting / fallback help
    name = user.get("full_name") or "there"
    template = GREETING_TEMPLATES.get(lang, GREETING_TEMPLATES["en"])
    return jsonify(
        {
            "reply": template.format(name=name, role=role),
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
            "safety_note": safety_note,
        }
    ), 200

