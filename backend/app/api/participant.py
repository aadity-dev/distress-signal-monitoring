import json
from typing import Optional, List
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from backend.app.db.session import get_db
from backend.app.core.config import settings
from backend.app.core.security import (
    decrypt_data_key,
    encrypt_text,
    decrypt_text,
)
from backend.app.models.entities import (
    Participant,
    ConsentRecord,
    Session,
    Message,
    MessageAnalysis,
    Checkin,
    DeletionRequest,
    gen_uuid,
    utc_now,
)
from backend.app.schemas.schemas import (
    ConsentCreateRequest,
    ConsentResponse,
    SessionResponse,
    MessageCreateRequest,
    MessagePostResponse,
    MessageItem,
    ReviewRequestResponse,
    CheckinCreateRequest,
    CheckinResponse,
    CheckinHistoryResponse,
    DeletionRequestResponse,
)
from backend.app.api.deps import get_current_participant, require_active_consent
from backend.app.services.conversation_templates import conversation_templates
from backend.app.services.safety_rules import safety_rule_service
from backend.app.services.research_classifier import research_classifier_service
from backend.app.services.case_service import case_service
from backend.app.services.deletion_service import deletion_service
from backend.app.services.audit_service import audit_service

router = APIRouter(tags=["participant"])


@router.post("/consent", response_model=ConsentResponse)
async def record_consent(
    body: ConsentCreateRequest,
    participant: Participant = Depends(get_current_participant),
    db: AsyncSession = Depends(get_db),
):
    """
    Records participant consent decision with age attestation (18+).
    'granted' strictly requires age_attested=True.
    """
    if body.choice == "granted" and not body.age_attested:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "AGE_ATTESTATION_REQUIRED", "message": "Age attestation (18+) is required for consent."},
        )

    rec = ConsentRecord(
        id=gen_uuid(),
        participant_id=participant.id,
        version=body.version,
        choice=body.choice,
        age_attested=body.age_attested,
        created_at=utc_now(),
    )
    db.add(rec)

    event_type = "CONSENT_GRANTED" if body.choice == "granted" else "CONSENT_DECLINED"
    await audit_service.record_event(
        db=db,
        event_type=event_type,
        actor_role="participant",
        metadata={"rule_set_version": body.version},
    )

    await db.commit()
    await db.refresh(rec)

    return ConsentResponse(
        status="recorded",
        version=rec.version,
        choice=rec.choice,
        age_attested=rec.age_attested,
        created_at=rec.created_at,
    )


@router.post("/consent/withdraw")
async def withdraw_consent(
    participant: Participant = Depends(get_current_participant),
    db: AsyncSession = Depends(get_db),
):
    """
    Withdraws consent immediately. Blocks subsequent message storage.
    Does not auto-delete data; informs participant of deletion endpoint.
    """
    rec = ConsentRecord(
        id=gen_uuid(),
        participant_id=participant.id,
        version="consent-v1.0",
        choice="withdrawn",
        age_attested=False,
        created_at=utc_now(),
    )
    db.add(rec)

    await audit_service.record_event(
        db=db,
        event_type="CONSENT_WITHDRAWN",
        actor_role="participant",
        metadata=None,
    )

    await db.commit()
    return {
        "status": "withdrawn",
        "message": "Consent has been withdrawn. No further messages will be processed. You may delete all stored demo data using POST /me/deletion-request.",
    }


@router.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    auth_data: tuple = Depends(require_active_consent),
    db: AsyncSession = Depends(get_db),
):
    """Starts a new conversation session for the consented participant."""
    participant, _ = auth_data
    session = Session(
        id=gen_uuid(),
        participant_id=participant.id,
        started_at=utc_now(),
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return SessionResponse(
        id=session.id,
        participant_id=session.participant_id,
        started_at=session.started_at,
        ended_at=session.ended_at,
    )


@router.post("/sessions/{session_id}/messages", response_model=MessagePostResponse)
async def post_message(
    session_id: str,
    body: MessageCreateRequest,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    auth_data: tuple = Depends(require_active_consent),
    db: AsyncSession = Depends(get_db),
):
    """
    Message pipeline executing Section 6.1:
    1. Verify cookie session -> participant -> session ownership.
    2. Verify active consent.
    3. Validate length (<= 2000 chars) and Idempotency-Key.
    4. Envelope encrypt and store message in transaction.
    5. Run deterministic safety rules. On exception, analysis_status = FAILED.
    6. Separately run research classifier in try/except; store with analysis_kind = RESEARCH_ML.
    7. If rule requires review, create or dedupe case + outbox row in same transaction.
    8. Return curated template reply.
    """
    participant, _ = auth_data

    # Verify session ownership
    sess_q = select(Session).where(
        Session.id == session_id,
        Session.participant_id == participant.id,
    )
    sess_res = await db.execute(sess_q)
    session = sess_res.scalar_one_or_none()

    if not session:
        # Return 404 for unknown or other participant's session
        await audit_service.record_event(
            db=db,
            event_type="UNAUTHORIZED_ACCESS_ATTEMPT",
            actor_role="anonymous",
            metadata=None,
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "SESSION_NOT_FOUND", "message": "Session not found"},
        )

    raw_data_key = decrypt_data_key(participant.data_key_encrypted)

    # Check Idempotency Key
    if idempotency_key:
        idem_q = select(Message).where(
            Message.session_id == session_id,
            Message.idempotency_key == idempotency_key,
        )
        idem_res = await db.execute(idem_q)
        existing_msg = idem_res.scalar_one_or_none()

        if existing_msg:
            # Decrypt existing message body
            existing_text = decrypt_text(existing_msg.body_ciphertext, raw_data_key)
            if existing_text == body.text:
                # Return original response idempotently
                reply_q = select(Message).where(
                    Message.session_id == session_id,
                    Message.created_at >= existing_msg.created_at,
                    Message.speaker == "system",
                ).order_by(Message.created_at.asc())
                reply_res = await db.execute(reply_q)
                system_reply = reply_res.scalars().first()
                reply_text = decrypt_text(system_reply.body_ciphertext, raw_data_key) if system_reply else conversation_templates.ACKNOWLEDGEMENT

                return MessagePostResponse(
                    message=MessageItem(
                        id=existing_msg.id,
                        speaker=existing_msg.speaker,
                        text=existing_text,
                        created_at=existing_msg.created_at,
                    ),
                    reply=MessageItem(
                        id=system_reply.id if system_reply else gen_uuid(),
                        speaker="system",
                        text=reply_text,
                        created_at=system_reply.created_at if system_reply else existing_msg.created_at,
                    ),
                    safety_status="IDEMPOTENT_OK",
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={"code": "IDEMPOTENCY_CONFLICT", "message": "Idempotency key reused with different payload"},
                )

    # In one transaction:
    msg_id = gen_uuid()
    ciphertext = encrypt_text(body.text, raw_data_key)

    msg = Message(
        id=msg_id,
        session_id=session_id,
        speaker="participant",
        body_ciphertext=ciphertext,
        idempotency_key=idempotency_key,
        created_at=utc_now(),
    )
    db.add(msg)

    # Run deterministic safety rules
    rule_result = safety_rule_service.run_rules(body.text, msg_id)
    analysis_status = rule_result.get("analysis_status", "COMPLETED")
    signals = rule_result.get("signals", [])

    analysis_entry = MessageAnalysis(
        id=gen_uuid(),
        message_id=msg_id,
        analysis_kind="SAFETY_RULES",
        version=rule_result.get("rule_set_version", settings.RULE_SET_VERSION),
        output_json=json.dumps(rule_result),
        analysis_status=analysis_status,
        created_at=utc_now(),
    )
    db.add(analysis_entry)

    # Separately run Research ML classifier if enabled (isolated)
    if settings.RESEARCH_CLASSIFIER_ENABLED:
        try:
            ml_result = research_classifier_service.classify(body.text)
            ml_entry = MessageAnalysis(
                id=gen_uuid(),
                message_id=msg_id,
                analysis_kind="RESEARCH_ML",
                version="m2-offline-v1",
                output_json=json.dumps(ml_result),
                analysis_status="COMPLETED",
                created_at=utc_now(),
            )
            db.add(ml_entry)
        except Exception:
            # ML failure never breaks safety pipeline
            pass

    # If rules indicate review needed, create/dedupe simulated case + outbox row
    trigger_categories = [
        s.get("category") for s in signals if s.get("category") in (
            "EXPLICIT_URGENT_LANGUAGE",
            "POSSIBLE_DISTRESS_LANGUAGE",
            "THREAT_FROM_OTHER_PERSON",
        )
    ]

    if trigger_categories:
        top_cat = trigger_categories[0]
        await case_service.create_or_dedupe_case(
            db=db,
            participant_id=participant.id,
            category=top_cat,
            trigger_message_id=msg_id,
            actor_role="system",
        )

    # Generate curated template reply
    reply_text = conversation_templates.get_reply_for_rule_result(
        analysis_status=analysis_status,
        signals=signals,
        text=body.text,
    )

    reply_msg_id = gen_uuid()
    reply_ciphertext = encrypt_text(reply_text, raw_data_key)
    reply_msg = Message(
        id=reply_msg_id,
        session_id=session_id,
        speaker="system",
        body_ciphertext=reply_ciphertext,
        created_at=utc_now(),
    )
    db.add(reply_msg)

    await db.commit()
    await db.refresh(msg)
    await db.refresh(reply_msg)

    return MessagePostResponse(
        message=MessageItem(
            id=msg.id,
            speaker=msg.speaker,
            text=body.text,
            created_at=msg.created_at,
        ),
        reply=MessageItem(
            id=reply_msg.id,
            speaker=reply_msg.speaker,
            text=reply_text,
            created_at=reply_msg.created_at,
        ),
        safety_status=analysis_status,
    )


@router.get("/sessions/{session_id}/messages", response_model=List[MessageItem])
async def get_session_messages(
    session_id: str,
    auth_data: tuple = Depends(require_active_consent),
    db: AsyncSession = Depends(get_db),
):
    """Retrieves decrypted messages belonging to the participant's session."""
    participant, _ = auth_data

    # Verify session ownership
    sess_q = select(Session).where(
        Session.id == session_id,
        Session.participant_id == participant.id,
    )
    sess_res = await db.execute(sess_q)
    session = sess_res.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "SESSION_NOT_FOUND", "message": "Session not found"},
        )

    raw_data_key = decrypt_data_key(participant.data_key_encrypted)

    q = (
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(Message.created_at.asc())
    )
    res = await db.execute(q)
    messages = res.scalars().all()

    items = []
    for m in messages:
        try:
            text = decrypt_text(m.body_ciphertext, raw_data_key)
        except Exception:
            text = "[Encrypted Content]"
        items.append(
            MessageItem(
                id=m.id,
                speaker=m.speaker,
                text=text,
                created_at=m.created_at,
            )
        )
    return items


@router.post("/sessions/{session_id}/review-requests", response_model=ReviewRequestResponse)
async def request_review(
    session_id: str,
    auth_data: tuple = Depends(require_active_consent),
    db: AsyncSession = Depends(get_db),
):
    """
    Explicit review request by participant.
    Always creates a simulated case regardless of rule analysis!
    """
    participant, _ = auth_data

    # Verify session
    sess_q = select(Session).where(
        Session.id == session_id,
        Session.participant_id == participant.id,
    )
    sess_res = await db.execute(sess_q)
    session = sess_res.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "SESSION_NOT_FOUND", "message": "Session not found"},
        )

    # Get last participant message in session as evidence
    msg_q = select(Message.id).where(
        Message.session_id == session_id,
        Message.speaker == "participant",
    ).order_by(Message.created_at.desc()).limit(1)
    msg_res = await db.execute(msg_q)
    last_msg_id = msg_res.scalar_one_or_none() or gen_uuid()

    case, _ = await case_service.create_or_dedupe_case(
        db=db,
        participant_id=participant.id,
        category="PARTICIPANT_REQUESTED_REVIEW",
        trigger_message_id=last_msg_id,
        actor_role="participant",
    )

    await db.commit()

    return ReviewRequestResponse(
        case_id=case.id,
        category="PARTICIPANT_REQUESTED_REVIEW",
        status="SIMULATED_QUEUE_CREATED",
        message="You requested a demo counsellor review. A simulated case has been created in the demo dashboard; no real counsellor is monitoring it.",
    )


@router.post("/sessions/{session_id}/end")
async def end_session(
    session_id: str,
    auth_data: tuple = Depends(require_active_consent),
    db: AsyncSession = Depends(get_db),
):
    """Ends the session idempotently."""
    participant, _ = auth_data
    sess_q = select(Session).where(
        Session.id == session_id,
        Session.participant_id == participant.id,
    )
    sess_res = await db.execute(sess_q)
    session = sess_res.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "SESSION_NOT_FOUND", "message": "Session not found"},
        )

    if not session.ended_at:
        session.ended_at = utc_now()
        await db.commit()

    return {"status": "ended", "session_id": session_id}


@router.post("/checkins", response_model=CheckinResponse)
async def submit_checkin(
    body: CheckinCreateRequest,
    auth_data: tuple = Depends(require_active_consent),
    db: AsyncSession = Depends(get_db),
):
    """
    Submits optional 1-5 check-in.
    Skipped values are stored as NULL (never 0).
    """
    participant, _ = auth_data

    checkin = Checkin(
        id=gen_uuid(),
        participant_id=participant.id,
        value=body.value if not body.skipped else None,
        skipped=body.skipped,
        scale_version=body.scale_version,
        created_at=utc_now(),
    )
    db.add(checkin)
    await db.commit()
    await db.refresh(checkin)

    return CheckinResponse(
        id=checkin.id,
        value=checkin.value,
        skipped=checkin.skipped,
        scale_version=checkin.scale_version,
        created_at=checkin.created_at,
    )


@router.get("/checkins", response_model=CheckinHistoryResponse)
async def get_checkins(
    auth_data: tuple = Depends(require_active_consent),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieves participant-reported check-in history.
    Calculates simple descriptive change indicator if valid checkins >= 3.
    """
    participant, _ = auth_data
    q = (
        select(Checkin)
        .where(Checkin.participant_id == participant.id)
        .order_by(Checkin.created_at.asc())
    )
    res = await db.execute(q)
    records = res.scalars().all()

    obs = [
        CheckinResponse(
            id=r.id,
            value=r.value,
            skipped=r.skipped,
            scale_version=r.scale_version,
            created_at=r.created_at,
        )
        for r in records
    ]

    valid_vals = [r.value for r in records if r.value is not None and not r.skipped]

    change_indicator = None
    if len(valid_vals) < 3:
        change_indicator = "Not enough check-ins to show a trend"
    else:
        # Simple descriptive change (e.g., comparing recent 2 with earlier)
        diff = valid_vals[-1] - valid_vals[0]
        if diff > 0:
            change_indicator = f"Self-reported score shifted +{diff} across {len(valid_vals)} check-ins (exploratory observation only)"
        elif diff < 0:
            change_indicator = f"Self-reported score shifted {diff} across {len(valid_vals)} check-ins (exploratory observation only)"
        else:
            change_indicator = f"Self-reported score unchanged across {len(valid_vals)} check-ins (exploratory observation only)"

    return CheckinHistoryResponse(
        observations=obs,
        total_count=len(obs),
        valid_count=len(valid_vals),
        change_indicator=change_indicator,
    )


@router.post("/me/deletion-request", response_model=DeletionRequestResponse)
async def request_deletion(
    participant: Participant = Depends(get_current_participant),
    db: AsyncSession = Depends(get_db),
):
    """
    Starts deletion workflow per Section 11.4:
    Immediately marks deleted_at, cryptographically erases keys, and deletes derived records.
    """
    del_req = await deletion_service.request_and_execute_deletion(
        db=db, participant_id=participant.id
    )
    return DeletionRequestResponse(
        id=del_req.id,
        status=del_req.status,
        requested_at=del_req.requested_at,
        completed_at=del_req.completed_at,
    )


@router.get("/me/deletion-request/{request_id}", response_model=DeletionRequestResponse)
async def get_deletion_status(
    request_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Polls status of a deletion request."""
    q = select(DeletionRequest).where(DeletionRequest.id == request_id)
    res = await db.execute(q)
    req = res.scalar_one_or_none()

    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "REQUEST_NOT_FOUND", "message": "Deletion request not found"},
        )

    return DeletionRequestResponse(
        id=req.id,
        status=req.status,
        requested_at=req.requested_at,
        completed_at=req.completed_at,
    )
