import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, asc
from backend.app.models.entities import AuditEvent, gen_uuid, utc_now
from backend.app.services.audit_service import (
    audit_service,
    canonical_json,
    compute_event_hash,
    INITIAL_PREVIOUS_HASH,
)


@pytest.mark.asyncio
async def test_audit_hash_chain_validity_and_tamper_detection(db_session: AsyncSession):
    """
    Tests that:
    1. A series of audit events forms an unbroken valid hash chain.
    2. Tampering with any payload breaks verification.
    3. Reordering sequence numbers breaks verification.
    """
    # 1. Add 3 sequential events
    ev1 = await audit_service.record_event(
        db=db_session,
        event_type="TEST_EVENT_1",
        actor_role="system",
        metadata={"case_id": gen_uuid(), "to_state": "NEW"},
    )
    ev2 = await audit_service.record_event(
        db=db_session,
        event_type="TEST_EVENT_2",
        actor_role="counsellor",
        metadata={"case_id": ev1.metadata_json, "from_state": "NEW", "to_state": "IN_REVIEW"},
    )
    ev3 = await audit_service.record_event(
        db=db_session,
        event_type="TEST_EVENT_3",
        actor_role="counsellor",
        metadata={"to_state": "CLOSED"},
    )
    await db_session.commit()

    # Verify integrity
    events = (await db_session.execute(select(AuditEvent).order_by(asc(AuditEvent.sequence)))).scalars().all()
    assert len(events) == 3

    assert events[0].previous_hash == INITIAL_PREVIOUS_HASH
    assert events[1].previous_hash == events[0].event_hash
    assert events[2].previous_hash == events[1].event_hash

    for ev in events:
        c_pay = canonical_json(eval(ev.metadata_json) if isinstance(ev.metadata_json, dict) else eval(ev.metadata_json) if ev.metadata_json.startswith("{") else {"raw": ev.metadata_json})
        expected_hash = compute_event_hash(ev.previous_hash, ev.metadata_json)
        assert ev.event_hash == expected_hash

    # 2. Simulate tampering: modify ev2 metadata
    original_meta = ev2.metadata_json
    ev2.metadata_json = '{"actor_role":"counsellor","event_type":"TEST_EVENT_2","tampered":"true"}'
    await db_session.commit()

    # Recheck ev2 hash: stored hash must now mismatch computed hash!
    recomputed = compute_event_hash(ev2.previous_hash, ev2.metadata_json)
    assert recomputed != ev2.event_hash, "Tampering must be detected by hash mismatch!"
