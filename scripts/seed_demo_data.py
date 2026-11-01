#!/usr/bin/env python3
"""
Seed Synthetic Demo Data Script
Seeds:
- Seeded counsellor account
- Synthetic consented participants (with envelope encryption keys)
- Check-ins (including skipped NULL handling)
- Chat conversations
- Safety rule analyses
- Simulated cases across states (NEW, IN_REVIEW, ACTION_RECORDED, CLOSED)
- Alert outbox records
- Evidence-linked summaries
- Hash-chained audit events
"""
import json
from datetime import datetime, timezone, timedelta
from backend.app.core.config import settings
from backend.app.core.security import (
    hash_password,
    generate_data_key,
    encrypt_data_key,
    encrypt_text,
    generate_opaque_token,
)
from backend.app.db.session import SyncSessionLocal
from backend.app.models.entities import (
    User,
    Participant,
    ConsentRecord,
    Session,
    Message,
    MessageAnalysis,
    Checkin,
    Case,
    CaseSummary,
    CaseReview,
    AlertOutbox,
    AuditEvent,
    gen_uuid,
    utc_now,
)
from backend.app.services.audit_service import canonical_json, compute_event_hash, INITIAL_PREVIOUS_HASH
from backend.app.services.summary_service import summary_service


def seed():
    session = SyncSessionLocal()
    try:
        print("[INFO] Seeding synthetic demonstration data...")

        # 1. Seed Counsellor Account
        counsellor_id = gen_uuid()
        counsellor = User(
            id=counsellor_id,
            role="counsellor",
            email=settings.SEED_COUNSELLOR_EMAIL.lower(),
            password_hash=hash_password(settings.SEED_COUNSELLOR_PASSWORD),
            created_at=utc_now() - timedelta(days=7),
        )
        session.add(counsellor)

        audit_events = []
        seq = 1
        prev_hash = INITIAL_PREVIOUS_HASH

        def add_audit(event_type: str, actor: str, meta: dict):
            nonlocal seq, prev_hash
            c_meta = canonical_json(meta)
            h = compute_event_hash(prev_hash, c_meta)
            ev = AuditEvent(
                id=gen_uuid(),
                sequence=seq,
                event_type=event_type,
                actor_role=actor,
                metadata_json=c_meta,
                previous_hash=prev_hash,
                event_hash=h,
                created_at=utc_now() - timedelta(days=5, hours=seq),
            )
            audit_events.append(ev)
            prev_hash = h
            seq += 1

        add_audit("USER_CREATED", "system", {"actor_role": "counsellor"})

        # 2. Seed Participant 1: Case in "NEW" state with Possible Distress Language
        p1_key_raw = generate_data_key()
        p1_key_enc = encrypt_data_key(p1_key_raw)
        p1_id = gen_uuid()
        p1_session_token = generate_opaque_token()

        p1 = Participant(
            id=p1_id,
            session_token=p1_session_token,
            data_key_id=gen_uuid(),
            data_key_encrypted=p1_key_enc,
            created_at=utc_now() - timedelta(days=3),
        )
        session.add(p1)

        # Consent
        p1_consent = ConsentRecord(
            id=gen_uuid(),
            participant_id=p1_id,
            version="consent-v1.0",
            choice="granted",
            age_attested=True,
            created_at=utc_now() - timedelta(days=3),
        )
        session.add(p1_consent)
        add_audit("CONSENT_GRANTED", "participant", {"rule_set_version": "consent-v1.0"})

        # Check-ins for P1 (3 observations with one skipped NULL)
        chk1 = Checkin(
            id=gen_uuid(),
            participant_id=p1_id,
            value=3,
            skipped=False,
            scale_version="checkin-v1",
            created_at=utc_now() - timedelta(days=3),
        )
        chk2 = Checkin(
            id=gen_uuid(),
            participant_id=p1_id,
            value=None,
            skipped=True,  # Skipped check-in handled as NULL
            scale_version="checkin-v1",
            created_at=utc_now() - timedelta(days=2),
        )
        chk3 = Checkin(
            id=gen_uuid(),
            participant_id=p1_id,
            value=2,
            skipped=False,
            scale_version="checkin-v1",
            created_at=utc_now() - timedelta(days=1),
        )
        session.add_all([chk1, chk2, chk3])

        # Chat session for P1
        s1_id = gen_uuid()
        s1 = Session(
            id=s1_id,
            participant_id=p1_id,
            started_at=utc_now() - timedelta(hours=5),
        )
        session.add(s1)

        p1_msg_text = "I feel completely overwhelmed lately and feel like giving up on everything."
        m1_id = gen_uuid()
        m1 = Message(
            id=m1_id,
            session_id=s1_id,
            speaker="participant",
            body_ciphertext=encrypt_text(p1_msg_text, p1_key_raw),
            created_at=utc_now() - timedelta(hours=5),
        )
        session.add(m1)

        # Rule analysis for m1
        p1_signals = [
            {
                "rule_id": "POSSIBLE_DISTRESS_LANGUAGE",
                "category": "POSSIBLE_DISTRESS_LANGUAGE",
                "evidence_start": 48,
                "evidence_end": 69,
                "uncertainty": "context_requires_human_review",
            }
        ]
        a1 = MessageAnalysis(
            id=gen_uuid(),
            message_id=m1_id,
            analysis_kind="SAFETY_RULES",
            version="rules-0.1.0",
            output_json=json.dumps({
                "analysis_id": gen_uuid(),
                "message_id": m1_id,
                "rule_set_version": "rules-0.1.0",
                "signals": p1_signals,
                "analysis_status": "COMPLETED",
            }),
            analysis_status="COMPLETED",
            created_at=utc_now() - timedelta(hours=5),
        )
        session.add(a1)

        # Case 1 (NEW)
        case1_id = gen_uuid()
        case1 = Case(
            id=case1_id,
            participant_id=p1_id,
            case_status="NEW",
            category="POSSIBLE_DISTRESS_LANGUAGE",
            trigger_message_ids=json.dumps([m1_id]),
            dedupe_key=f"{p1_id}:POSSIBLE_DISTRESS_LANGUAGE",
            created_at=utc_now() - timedelta(hours=5),
            updated_at=utc_now() - timedelta(hours=5),
        )
        session.add(case1)

        outbox1 = AlertOutbox(
            id=gen_uuid(),
            case_id=case1_id,
            delivery_status="DELIVERED_TO_DEMO_QUEUE",
            attempt_count=1,
            created_at=utc_now() - timedelta(hours=5),
            updated_at=utc_now() - timedelta(hours=5),
        )
        session.add(outbox1)
        add_audit("CASE_CREATED", "system", {"case_id": case1_id, "to_state": "NEW"})
        add_audit("OUTBOX_DELIVERED", "system", {"case_id": case1_id, "to_state": "DELIVERED_TO_DEMO_QUEUE"})

        # Summary for Case 1
        draft1 = summary_service.generate_extractive_summary([
            {"id": m1_id, "speaker": "participant", "text": p1_msg_text, "created_at": utc_now().isoformat()}
        ])
        cs1 = CaseSummary(
            id=gen_uuid(),
            case_id=case1_id,
            ai_draft_json=json.dumps(draft1),
            human_version_json=None,
            source_message_ids=json.dumps([m1_id]),
            generator_version="summary-extractor-v1.0",
            review_status="DRAFT",
            created_at=utc_now() - timedelta(hours=4),
            updated_at=utc_now() - timedelta(hours=4),
        )
        session.add(cs1)

        # 3. Seed Participant 2: Participant-requested Review case in "IN_REVIEW" state
        p2_key_raw = generate_data_key()
        p2_key_enc = encrypt_data_key(p2_key_raw)
        p2_id = gen_uuid()

        p2 = Participant(
            id=p2_id,
            session_token=generate_opaque_token(),
            data_key_id=gen_uuid(),
            data_key_encrypted=p2_key_enc,
            created_at=utc_now() - timedelta(days=2),
        )
        session.add(p2)

        p2_consent = ConsentRecord(
            id=gen_uuid(),
            participant_id=p2_id,
            version="consent-v1.0",
            choice="granted",
            age_attested=True,
            created_at=utc_now() - timedelta(days=2),
        )
        session.add(p2_consent)

        s2_id = gen_uuid()
        s2 = Session(
            id=s2_id,
            participant_id=p2_id,
            started_at=utc_now() - timedelta(hours=8),
        )
        session.add(s2)

        m2_text = "I would appreciate having a simulated counsellor review my messages when someone is available."
        m2_id = gen_uuid()
        m2 = Message(
            id=m2_id,
            session_id=s2_id,
            speaker="participant",
            body_ciphertext=encrypt_text(m2_text, p2_key_raw),
            created_at=utc_now() - timedelta(hours=8),
        )
        session.add(m2)

        case2_id = gen_uuid()
        case2 = Case(
            id=case2_id,
            participant_id=p2_id,
            case_status="IN_REVIEW",
            category="PARTICIPANT_REQUESTED_REVIEW",
            trigger_message_ids=json.dumps([m2_id]),
            dedupe_key=f"{p2_id}:PARTICIPANT_REQUESTED_REVIEW",
            created_at=utc_now() - timedelta(hours=8),
            updated_at=utc_now() - timedelta(hours=7),
        )
        session.add(case2)

        outbox2 = AlertOutbox(
            id=gen_uuid(),
            case_id=case2_id,
            delivery_status="DELIVERED_TO_DEMO_QUEUE",
            attempt_count=1,
            created_at=utc_now() - timedelta(hours=8),
            updated_at=utc_now() - timedelta(hours=8),
        )
        session.add(outbox2)
        add_audit("CASE_CREATED", "participant", {"case_id": case2_id, "to_state": "NEW"})
        add_audit("CASE_VIEWED", "counsellor", {"case_id": case2_id})
        add_audit("CASE_TRANSITION", "counsellor", {"case_id": case2_id, "from_state": "NEW", "to_state": "IN_REVIEW"})

        # Summary for Case 2
        draft2 = summary_service.generate_extractive_summary([
            {"id": m2_id, "speaker": "participant", "text": m2_text, "created_at": utc_now().isoformat()}
        ])
        cs2 = CaseSummary(
            id=gen_uuid(),
            case_id=case2_id,
            ai_draft_json=json.dumps(draft2),
            human_version_json=None,
            source_message_ids=json.dumps([m2_id]),
            generator_version="summary-extractor-v1.0",
            review_status="DRAFT",
            created_at=utc_now() - timedelta(hours=7),
            updated_at=utc_now() - timedelta(hours=7),
        )
        session.add(cs2)

        # 4. Seed Participant 3: Case in "CLOSED" state with human review note
        p3_key_raw = generate_data_key()
        p3_key_enc = encrypt_data_key(p3_key_raw)
        p3_id = gen_uuid()

        p3 = Participant(
            id=p3_id,
            session_token=generate_opaque_token(),
            data_key_id=gen_uuid(),
            data_key_encrypted=p3_key_enc,
            created_at=utc_now() - timedelta(days=4),
        )
        session.add(p3)

        p3_consent = ConsentRecord(
            id=gen_uuid(),
            participant_id=p3_id,
            version="consent-v1.0",
            choice="granted",
            age_attested=True,
            created_at=utc_now() - timedelta(days=4),
        )
        session.add(p3_consent)

        s3_id = gen_uuid()
        s3 = Session(
            id=s3_id,
            participant_id=p3_id,
            started_at=utc_now() - timedelta(days=1),
        )
        session.add(s3)

        m3_text = "I've been dealing with a lot of stress from work exams, but feeling slightly better after talking."
        m3_id = gen_uuid()
        m3 = Message(
            id=m3_id,
            session_id=s3_id,
            speaker="participant",
            body_ciphertext=encrypt_text(m3_text, p3_key_raw),
            created_at=utc_now() - timedelta(days=1),
        )
        session.add(m3)

        case3_id = gen_uuid()
        case3 = Case(
            id=case3_id,
            participant_id=p3_id,
            case_status="CLOSED",
            category="POSSIBLE_DISTRESS_LANGUAGE",
            trigger_message_ids=json.dumps([m3_id]),
            dedupe_key=f"{p3_id}:POSSIBLE_DISTRESS_LANGUAGE",
            created_at=utc_now() - timedelta(days=1),
            updated_at=utc_now() - timedelta(hours=10),
        )
        session.add(case3)

        outbox3 = AlertOutbox(
            id=gen_uuid(),
            case_id=case3_id,
            delivery_status="DELIVERED_TO_DEMO_QUEUE",
            attempt_count=1,
            created_at=utc_now() - timedelta(days=1),
            updated_at=utc_now() - timedelta(days=1),
        )
        session.add(outbox3)

        review3 = CaseReview(
            id=gen_uuid(),
            case_id=case3_id,
            counsellor_id=counsellor_id,
            note="Simulated review conducted. Participant indicated temporary exam stress, no urgent safety indications present.",
            action="CLOSED_WITH_REVIEW",
            created_at=utc_now() - timedelta(hours=10),
        )
        session.add(review3)

        add_audit("CASE_CREATED", "system", {"case_id": case3_id, "to_state": "NEW"})
        add_audit("CASE_VIEWED", "counsellor", {"case_id": case3_id})
        add_audit("CASE_TRANSITION", "counsellor", {"case_id": case3_id, "from_state": "NEW", "to_state": "IN_REVIEW"})
        add_audit("CASE_TRANSITION", "counsellor", {"case_id": case3_id, "from_state": "IN_REVIEW", "to_state": "CLOSED"})

        # Summary for Case 3
        draft3 = summary_service.generate_extractive_summary([
            {"id": m3_id, "speaker": "participant", "text": m3_text, "created_at": utc_now().isoformat()}
        ])
        cs3 = CaseSummary(
            id=gen_uuid(),
            case_id=case3_id,
            ai_draft_json=json.dumps(draft3),
            human_version_json=json.dumps({"verified_notes": "Reviewed and acknowledged exam stress."}),
            source_message_ids=json.dumps([m3_id]),
            generator_version="summary-extractor-v1.0",
            review_status="APPROVED",
            created_at=utc_now() - timedelta(days=1),
            updated_at=utc_now() - timedelta(hours=10),
        )
        session.add(cs3)

        # Commit all audit events
        for ev in audit_events:
            session.add(ev)

        session.commit()
        print(f"[SUCCESS] Synthetic data seeded successfully with {len(audit_events)} audit events!")
    finally:
        session.close()


if __name__ == "__main__":
    seed()
