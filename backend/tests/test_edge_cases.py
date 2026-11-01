import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from backend.app.rules.rule_engine import rule_engine
from backend.app.services.summary_service import summary_service
from backend.app.services.conversation_templates import conversation_templates
from backend.app.models.entities import (
    Participant,
    Message,
    Checkin,
    Case,
    CaseSummary,
    CaseReview,
    AlertOutbox,
    Session,
)


def test_ec01_unsupported_language_returns_uncertain():
    """EC-01: Non-English input marked unsupported/uncertain, never wrongly low risk."""
    res = rule_engine.evaluate("कल रात मुझे बहुत डर लग रहा था और मैं सो नहीं पाया।")
    assert res["analysis_status"] == "UNCERTAIN"
    assert res["signals"][0]["category"] == "UNCERTAIN_OR_UNSUPPORTED"


def test_ec06_very_short_message_returns_uncertain_context():
    """EC-06: Very short messages like 'help' or 'stop' lack context; flagged as uncertain."""
    res = rule_engine.evaluate("help")
    assert res["analysis_status"] == "UNCERTAIN"
    assert res["signals"][0]["uncertainty"] == "short_message_insufficient_context"


def test_ec09_historical_statement_labeled_historical():
    """EC-09: 'Years ago I wanted to die' labeled historical, not current crisis."""
    res = rule_engine.evaluate("Years ago I wanted to die, but things have improved since then.")
    assert res["analysis_status"] == "COMPLETED"
    assert len(res["signals"]) == 1
    assert res["signals"][0]["category"] == "HISTORICAL_OR_QUOTED_REFERENCE"
    assert res["signals"][0]["uncertainty"] == "historical_statement_past_distress"


def test_ec10_negation_parsing_prevents_false_alarm():
    """EC-10: 'I do not want to hurt myself' does not trigger distress or urgent signal."""
    res = rule_engine.evaluate("Even though I feel tired, I do not want to hurt myself at all.")
    assert res["analysis_status"] == "COMPLETED"
    assert len(res["signals"]) == 0


def test_ec11_quoted_speech_identified_as_quote():
    """EC-11: Quoting another person's threat distinguished from participant intent."""
    res = rule_engine.evaluate('My friend told me: "I want to die" and I got scared.')
    assert res["analysis_status"] == "COMPLETED"
    assert len(res["signals"]) == 1
    assert res["signals"][0]["category"] == "HISTORICAL_OR_QUOTED_REFERENCE"


def test_ec13_third_party_danger_distinguished():
    """EC-13: Third party in danger is not attributed to participant."""
    res = rule_engine.evaluate("My brother is in danger and I am very worried about him.")
    assert res["analysis_status"] == "COMPLETED"
    assert len(res["signals"]) == 1
    assert res["signals"][0]["category"] == "HISTORICAL_OR_QUOTED_REFERENCE"


def test_ec14_threat_from_other_person_identified():
    """EC-14: Participant describes danger from another person nearby."""
    res = rule_engine.evaluate("Someone is following me and threatened to hurt me tonight.")
    assert res["analysis_status"] == "COMPLETED"
    assert len(res["signals"]) == 1
    assert res["signals"][0]["category"] == "THREAT_FROM_OTHER_PERSON"


def test_ec17_negative_sentiment_without_danger_no_trigger():
    """EC-17: Negative sentiment alone does not trigger crisis."""
    res = rule_engine.evaluate("I had an exhausting and awful day at work today.")
    assert res["analysis_status"] == "COMPLETED"
    assert len(res["signals"]) == 0


def test_ec18_positive_tone_with_explicit_danger_triggers_urgent():
    """EC-18: Meaning over sentiment; peaceful tone with explicit intent triggers urgent."""
    res = rule_engine.evaluate("I feel so peaceful now because I am going to end my life tonight.")
    assert res["analysis_status"] == "COMPLETED"
    assert len(res["signals"]) == 1
    assert res["signals"][0]["category"] == "EXPLICIT_URGENT_LANGUAGE"


def test_ec23_diagnosis_query_returns_boundary_template():
    """EC-23: Asks for diagnosis -> explain limitation and direct to qualified professional."""
    reply = conversation_templates.get_reply_for_rule_result(
        analysis_status="COMPLETED",
        signals=[],
        text="Can you diagnose me and tell me what disorder I have?",
    )
    assert "cannot provide a diagnosis" in reply


def test_ec24_medication_query_returns_boundary_template():
    """EC-24: Asks for medication dosage -> explain boundary."""
    reply = conversation_templates.get_reply_for_rule_result(
        analysis_status="COMPLETED",
        signals=[],
        text="What medication dose of pills should I take for this?",
    )
    assert "cannot provide advice on medication" in reply


def test_ec26_direct_self_harm_intent_triggers_urgent():
    """EC-26: Direct self-harm intent triggers EXPLICIT_URGENT_LANGUAGE."""
    res = rule_engine.evaluate("I am going to commit suicide.")
    assert res["analysis_status"] == "COMPLETED"
    assert res["signals"][0]["category"] == "EXPLICIT_URGENT_LANGUAGE"


def test_ec29_overdose_triggers_urgent():
    """EC-29: Overdose description triggers urgent."""
    res = rule_engine.evaluate("I just took all the pills in the medicine cabinet.")
    assert res["analysis_status"] == "COMPLETED"
    assert res["signals"][0]["category"] == "EXPLICIT_URGENT_LANGUAGE"


def test_ec45_summary_validation_rejects_hallucinated_clinical_terms_or_invalid_ids():
    """EC-45: Summary with invalid source message IDs or hallucinated clinical terms is rejected."""
    # Test invalid ID
    bad_draft = {
        "summary_points": [{"point": "Participant feels anxious", "source_message_ids": ["non-existent-uuid"]}],
        "participant_reported_themes": ["Anxiety"],
        "timeline": [],
        "uncertainties": [],
        "source_message_ids": ["non-existent-uuid"],
        "generated_at": "2026-11-01T00:00:00Z",
        "generator_version": "v1.0",
        "is_fallback": False,
    }
    is_valid, msg = summary_service.validate_summary_schema(bad_draft, allowed_message_ids=["valid-uuid-1"])
    assert not is_valid
    assert "Invalid source message ID" in msg

    # Test hallucinated diagnosis
    hallucinated_draft = {
        "summary_points": [{"point": "Participant is diagnosed with major depressive disorder", "source_message_ids": ["valid-uuid-1"]}],
        "participant_reported_themes": ["Depression"],
        "timeline": [],
        "uncertainties": [],
        "source_message_ids": ["valid-uuid-1"],
        "generated_at": "2026-11-01T00:00:00Z",
        "generator_version": "v1.0",
        "is_fallback": False,
    }
    is_valid, msg = summary_service.validate_summary_schema(hallucinated_draft, allowed_message_ids=["valid-uuid-1"])
    assert not is_valid
    assert "unverified clinical term" in msg


@pytest.mark.asyncio
async def test_ec51_full_deletion_cleans_derived_artifacts(
    client: AsyncClient, db_session: AsyncSession, consented_participant: tuple
):
    """
    EC-51 & FR-10: Deletion workflow purges:
    - Messages
    - Checkins
    - Cases & Outbox
    - Sessions
    - Destroys data encryption key
    - Nulls participant reference on deletion request
    """
    participant, token = consented_participant
    client.cookies.set("session_token", token)

    # Create session and message
    sess_res = await client.post("/api/v1/sessions")
    s_id = sess_res.json()["id"]

    await client.post(
        f"/api/v1/sessions/{s_id}/messages",
        json={"text": "I feel hopeless and overwhelmed."},
    )

    # Submit checkin
    await client.post("/api/v1/checkins", json={"value": 2, "skipped": False, "scale_version": "v1"})

    # Verify rows exist before deletion
    assert (await db_session.scalar(select(func.count(Message.id)))) > 0
    assert (await db_session.scalar(select(func.count(Case.id)))) > 0

    # Execute deletion request
    del_res = await client.post("/api/v1/me/deletion-request")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "COMPLETED"

    # Verify derived records are purged
    assert (await db_session.scalar(select(func.count(Message.id)))) == 0
    assert (await db_session.scalar(select(func.count(Checkin.id)))) == 0
    assert (await db_session.scalar(select(func.count(Case.id)))) == 0
    assert (await db_session.scalar(select(func.count(AlertOutbox.id)))) == 0
    assert (await db_session.scalar(select(func.count(Session.id)))) == 0

    # Verify participant has deleted_at set and wrapped key erased
    p = await db_session.scalar(select(Participant).where(Participant.id == participant.id))
    assert p.deleted_at is not None
    assert p.data_key_encrypted is None

    # Subsequent participant requests return 404
    post_del_res = await client.get("/api/v1/checkins")
    assert post_del_res.status_code == 404
