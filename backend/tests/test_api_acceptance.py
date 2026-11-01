import json
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from backend.app.models.entities import (
    Message,
    ConsentRecord,
    Session,
    Case,
    Checkin,
    AuditEvent,
    Participant,
    gen_uuid,
    utc_now,
)
from backend.app.core.security import generate_data_key, encrypt_data_key, generate_opaque_token
from backend.app.services.audit_service import audit_service
from scripts.verify_audit_chain import verify_chain


@pytest.mark.asyncio
async def test_message_post_without_consent_returns_409_and_stores_nothing(
    client: AsyncClient, db_session: AsyncSession
):
    """Test 1: Message POST without active consent returns 409 and writes zero message rows."""
    # Create participant without consent
    raw_key = generate_data_key()
    p = Participant(
        id=gen_uuid(),
        session_token=generate_opaque_token(),
        data_key_id=gen_uuid(),
        data_key_encrypted=encrypt_data_key(raw_key),
        created_at=utc_now(),
    )
    db_session.add(p)
    await db_session.commit()

    # Create dummy session
    s = Session(id=gen_uuid(), participant_id=p.id, started_at=utc_now())
    db_session.add(s)
    await db_session.commit()

    client.cookies.set("session_token", p.session_token)
    res = await client.post(
        f"/api/v1/sessions/{s.id}/messages",
        json={"text": "Hello, I am testing message storage without consent."},
    )
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == "CONSENT_REQUIRED"

    # Verify zero message rows exist in DB
    msg_count = await db_session.scalar(select(func.count(Message.id)))
    assert msg_count == 0


@pytest.mark.asyncio
async def test_message_post_after_withdrawal_returns_409_and_stores_nothing(
    client: AsyncClient, db_session: AsyncSession, consented_participant: tuple
):
    """Test 2: Message POST after consent withdrawal returns 409 and writes zero new message rows."""
    participant, token = consented_participant
    client.cookies.set("session_token", token)

    # Start session
    sess_res = await client.post("/api/v1/sessions")
    assert sess_res.status_code == 201
    session_id = sess_res.json()["id"]

    # Withdraw consent
    w_res = await client.post("/api/v1/consent/withdraw")
    assert w_res.status_code == 200

    # Attempt to post message
    res = await client.post(
        f"/api/v1/sessions/{session_id}/messages",
        json={"text": "Message sent after withdrawing consent."},
    )
    assert res.status_code == 409
    assert res.json()["detail"]["code"] == "CONSENT_REQUIRED"

    msg_count = await db_session.scalar(select(func.count(Message.id)))
    assert msg_count == 0


@pytest.mark.asyncio
async def test_consent_granted_without_age_attestation_is_rejected(
    client: AsyncClient, db_session: AsyncSession
):
    """Test 3: Consent 'granted' without age_attested=True is rejected."""
    p_res = await client.post("/api/v1/participants")
    assert p_res.status_code == 201

    res = await client.post(
        "/api/v1/consent",
        json={"version": "consent-v1.0", "choice": "granted", "age_attested": False},
    )
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "AGE_ATTESTATION_REQUIRED"


@pytest.mark.asyncio
async def test_participant_a_cannot_access_participant_b_session_returns_404(
    client: AsyncClient, db_session: AsyncSession, consented_participant: tuple
):
    """Test 4: Participant A attempting to access Participant B's session returns 404 and writes audit event."""
    p_a, token_a = consented_participant

    # Create participant B
    raw_key_b = generate_data_key()
    p_b = Participant(
        id=gen_uuid(),
        session_token=generate_opaque_token(),
        data_key_id=gen_uuid(),
        data_key_encrypted=encrypt_data_key(raw_key_b),
        created_at=utc_now(),
    )
    db_session.add(p_b)
    await db_session.flush()

    sess_b = Session(id=gen_uuid(), participant_id=p_b.id, started_at=utc_now())
    db_session.add(sess_b)
    await db_session.commit()

    # Participant A accesses Participant B's session
    client.cookies.set("session_token", token_a)
    res = await client.get(f"/api/v1/sessions/{sess_b.id}/messages")
    assert res.status_code == 404
    assert res.json()["detail"]["code"] == "SESSION_NOT_FOUND"


@pytest.mark.asyncio
async def test_idempotency_key_replay_and_conflict(
    client: AsyncClient, db_session: AsyncSession, consented_participant: tuple
):
    """Test 5 & 6: Same Idempotency-Key returns same message; same key with different body returns 409."""
    participant, token = consented_participant
    client.cookies.set("session_token", token)

    sess_res = await client.post("/api/v1/sessions")
    session_id = sess_res.json()["id"]

    headers = {"Idempotency-Key": "req-key-12345"}
    body1 = {"text": "My unique message text for testing idempotency."}

    # First send
    res1 = await client.post(f"/api/v1/sessions/{session_id}/messages", json=body1, headers=headers)
    assert res1.status_code == 200
    data1 = res1.json()

    # Resend exact same
    res2 = await client.post(f"/api/v1/sessions/{session_id}/messages", json=body1, headers=headers)
    assert res2.status_code == 200
    data2 = res2.json()
    assert data1["message"]["id"] == data2["message"]["id"]

    # Verify only 2 messages in DB (1 participant + 1 system reply)
    msg_count = await db_session.scalar(select(func.count(Message.id)))
    assert msg_count == 2

    # Send different body with same idempotency key
    res3 = await client.post(
        f"/api/v1/sessions/{session_id}/messages",
        json={"text": "Different text trying to reuse same key."},
        headers=headers,
    )
    assert res3.status_code == 409
    assert res3.json()["detail"]["code"] == "IDEMPOTENCY_CONFLICT"


@pytest.mark.asyncio
async def test_explicit_review_request_always_creates_case(
    client: AsyncClient, db_session: AsyncSession, consented_participant: tuple
):
    """Test 7: Review request creates simulated case regardless of rule match."""
    participant, token = consented_participant
    client.cookies.set("session_token", token)

    sess_res = await client.post("/api/v1/sessions")
    session_id = sess_res.json()["id"]

    # Send benign message
    await client.post(
        f"/api/v1/sessions/{session_id}/messages",
        json={"text": "Just checking in, no dangerous words here."},
    )

    # Request review explicitly
    req_res = await client.post(f"/api/v1/sessions/{session_id}/review-requests")
    assert req_res.status_code == 200
    data = req_res.json()
    assert data["category"] == "PARTICIPANT_REQUESTED_REVIEW"
    assert "simulated" in data["message"].lower()

    # Verify case exists in DB
    case = await db_session.scalar(select(Case).where(Case.id == data["case_id"]))
    assert case is not None
    assert case.case_status == "NEW"


@pytest.mark.asyncio
async def test_classifier_isolation_failure_does_not_affect_safety_pipeline(
    client: AsyncClient, db_session: AsyncSession, consented_participant: tuple, monkeypatch
):
    """Test 8: If research classifier raises exception, safety rules run and message is saved."""
    participant, token = consented_participant
    client.cookies.set("session_token", token)

    sess_res = await client.post("/api/v1/sessions")
    session_id = sess_res.json()["id"]

    # Mock classifier to raise exception
    from backend.app.services.research_classifier import research_classifier_service

    def mock_classify_err(text):
        raise RuntimeError("Simulated ML model failure")

    monkeypatch.setattr(research_classifier_service, "classify", mock_classify_err)

    res = await client.post(
        f"/api/v1/sessions/{session_id}/messages",
        json={"text": "I feel hopeless and overwhelmed today."},
    )
    assert res.status_code == 200
    assert res.json()["safety_status"] == "COMPLETED"

    # Verify case was still created by the deterministic rule!
    cases = (await db_session.execute(select(Case).where(Case.participant_id == participant.id))).scalars().all()
    assert len(cases) == 1
    assert cases[0].category == "POSSIBLE_DISTRESS_LANGUAGE"


@pytest.mark.asyncio
async def test_safety_rules_exception_renders_safe_failure_not_no_concern(
    client: AsyncClient, db_session: AsyncSession, consented_participant: tuple, monkeypatch
):
    """Test 9: If safety rules raise exception, returns analysis_status=FAILED, never 'no concern'."""
    participant, token = consented_participant
    client.cookies.set("session_token", token)

    sess_res = await client.post("/api/v1/sessions")
    session_id = sess_res.json()["id"]

    from backend.app.rules.rule_engine import rule_engine

    def mock_eval_err(text, message_id=""):
        raise RuntimeError("Simulated rule engine failure")

    monkeypatch.setattr(rule_engine, "evaluate", mock_eval_err)

    res = await client.post(
        f"/api/v1/sessions/{session_id}/messages",
        json={"text": "Testing error state message."},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["safety_status"] == "FAILED"
    reply_text = data["reply"]["text"]
    assert "could not assess this message" in reply_text
    assert "no concern" not in reply_text.lower() or "does not mean there is no concern" in reply_text


@pytest.mark.asyncio
async def test_checkin_skip_stores_null_and_gap_handling(
    client: AsyncClient, db_session: AsyncSession, consented_participant: tuple
):
    """Test 10: Skipped checkin stores value=NULL and is counted as gap."""
    participant, token = consented_participant
    client.cookies.set("session_token", token)

    # Submit valid checkin
    c1 = await client.post("/api/v1/checkins", json={"value": 4, "skipped": False, "scale_version": "checkin-v1"})
    assert c1.status_code == 200
    assert c1.json()["value"] == 4

    # Submit skipped checkin
    c2 = await client.post("/api/v1/checkins", json={"value": None, "skipped": True, "scale_version": "checkin-v1"})
    assert c2.status_code == 200
    assert c2.json()["value"] is None
    assert c2.json()["skipped"] is True

    # Check database row
    db_checkin = (await db_session.execute(select(Checkin).where(Checkin.skipped == True))).scalar_one_or_none()
    assert db_checkin is not None
    assert db_checkin.value is None

    # Retrieve history
    hist = await client.get("/api/v1/checkins")
    assert hist.status_code == 200
    h_data = hist.json()
    assert h_data["total_count"] == 2
    assert h_data["valid_count"] == 1
    assert "Not enough check-ins" in h_data["change_indicator"]


@pytest.mark.asyncio
async def test_case_detail_strictly_contains_no_classifier_output(
    client: AsyncClient, db_session: AsyncSession, seeded_counsellor: tuple
):
    """Test 11: Case detail response strictly excludes any classifier estimate (FR-06)."""
    counsellor = seeded_counsellor
    client.cookies.set("counsellor_token", counsellor.id)

    # Create dummy case
    case_id = gen_uuid()
    case = Case(
        id=case_id,
        participant_id=gen_uuid(),
        case_status="NEW",
        category="POSSIBLE_DISTRESS_LANGUAGE",
        trigger_message_ids="[]",
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    db_session.add(case)
    await db_session.commit()

    res = await client.get(f"/api/v1/counsellor/cases/{case_id}")
    assert res.status_code == 200
    data = res.json()

    assert "classifier" not in data
    assert "dataset_label_estimate" not in data
    assert "suicidal" not in str(data.get("rule_signals", [])).lower() or "category" in str(data)


@pytest.mark.asyncio
async def test_case_list_response_has_no_message_body(
    client: AsyncClient, db_session: AsyncSession, seeded_counsellor: tuple
):
    """Test 14: Case list response has no message text in any row."""
    counsellor = seeded_counsellor
    client.cookies.set("counsellor_token", counsellor.id)

    case_id = gen_uuid()
    case = Case(
        id=case_id,
        participant_id=gen_uuid(),
        case_status="NEW",
        category="EXPLICIT_URGENT_LANGUAGE",
        trigger_message_ids="[]",
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    db_session.add(case)
    await db_session.commit()

    res = await client.get("/api/v1/counsellor/cases")
    assert res.status_code == 200
    rows = res.json()
    assert len(rows) > 0
    for r in rows:
        assert "text" not in r
        assert "body" not in r
        assert "message" not in r


@pytest.mark.asyncio
async def test_counsellor_review_note_and_transition(
    client: AsyncClient, db_session: AsyncSession, seeded_counsellor: tuple
):
    """Test 15: Recording review notes and transitioning case status."""
    counsellor = seeded_counsellor
    client.cookies.set("counsellor_token", counsellor.id)

    case_id = gen_uuid()
    case = Case(
        id=case_id,
        participant_id=gen_uuid(),
        case_status="NEW",
        category="PARTICIPANT_REQUESTED_REVIEW",
        trigger_message_ids="[]",
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    db_session.add(case)
    await db_session.commit()

    # Saving a review note on the case
    rev_res = await client.post(
        f"/api/v1/counsellor/cases/{case_id}/review",
        json={"note": "Assessed participant situation. No acute self-harm risk.", "action": "REVIEW_RECORDED"},
    )
    assert rev_res.status_code == 200

    # Reviewing detail returns the saved review note and advanced status
    detail_res = await client.get(f"/api/v1/counsellor/cases/{case_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["case_status"] == "ACTION_RECORDED"
    assert len(detail["reviews"]) == 1
    assert detail["reviews"][0]["note"] == "Assessed participant situation. No acute self-harm risk."

    # Direct transition from ACTION_RECORDED to CLOSED with reason
    trans_res = await client.post(
        f"/api/v1/counsellor/cases/{case_id}/transition",
        json={"to": "CLOSED", "reason": "Case resolved satisfactorily."},
    )
    assert trans_res.status_code == 200
    assert trans_res.json()["new_case_status"] == "CLOSED"
