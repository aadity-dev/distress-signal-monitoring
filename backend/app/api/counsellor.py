import json
from datetime import timezone
from typing import Optional, List
from fastapi import APIRouter, Depends, Response, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from backend.app.db.session import get_db
from backend.app.core.config import settings
from backend.app.core.security import (
    verify_password,
    decrypt_data_key,
    decrypt_text,
)
from backend.app.models.entities import (
    User,
    Case,
    AlertOutbox,
    Message,
    MessageAnalysis,
    Checkin,
    CaseSummary,
    CaseReview,
    AuditEvent,
    Participant,
    gen_uuid,
    utc_now,
)
from backend.app.schemas.schemas import (
    LoginRequest,
    LoginResponse,
    CaseListItem,
    CaseDetailResponse,
    CaseReviewItem,
    TriggerMessageItem,
    CheckinResponse,
    TransitionRequest,
    ReviewNoteRequest,
    SummaryApproveRequest,
    SummaryEditRequest,
)
from backend.app.api.deps import get_current_counsellor
from backend.app.services.case_service import case_service
from backend.app.services.summary_service import summary_service
from backend.app.services.audit_service import audit_service
from backend.app.services.outbox_worker import outbox_worker

router = APIRouter(tags=["counsellor"])


@router.post("/auth/login", response_model=LoginResponse)
async def counsellor_login(
    body: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Counsellor login with generic error message and metadata-only audit."""
    q = select(User).where(User.email == body.email.strip().lower(), User.disabled_at.is_(None))
    res = await db.execute(q)
    user = res.scalar_one_or_none()

    if not user or not verify_password(body.password, user.password_hash):
        await audit_service.record_event(
            db=db,
            event_type="LOGIN_FAILED",
            actor_role="anonymous",
            metadata=None,
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Invalid email or password."},
        )

    await audit_service.record_event(
        db=db,
        event_type="LOGIN_SUCCESS",
        actor_role="counsellor",
        metadata=None,
    )
    await db.commit()

    # Set HttpOnly counsellor cookie
    response.set_cookie(
        key=settings.COUNSELLOR_COOKIE_NAME,
        value=user.id,
        httponly=True,
        secure=False if settings.APP_ENV == "development" else True,
        samesite="lax" if settings.APP_ENV == "development" else "strict",
        path="/",
    )

    return LoginResponse(
        token=user.id,
        role=user.role,
        email=user.email,
    )


@router.post("/auth/logout")
async def counsellor_logout(
    response: Response,
    user: User = Depends(get_current_counsellor),
    db: AsyncSession = Depends(get_db),
):
    """Counsellor logout."""
    response.delete_cookie(settings.COUNSELLOR_COOKIE_NAME)
    await audit_service.record_event(
        db=db,
        event_type="LOGOUT",
        actor_role="counsellor",
        metadata=None,
    )
    await db.commit()
    return {"status": "logged_out"}


@router.get("/counsellor/cases", response_model=List[CaseListItem])
async def list_cases(
    case_status: Optional[str] = Query(None),
    delivery_status: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    user: User = Depends(get_current_counsellor),
    db: AsyncSession = Depends(get_db),
):
    """
    Lists cases with minimal metadata.
    Strictly NO message text is included in list rows (Section 12.4).
    """
    # Trigger outbox processor to advance simulated states
    await outbox_worker.process_pending_outbox_events(db)

    conditions = []
    if case_status:
        conditions.append(Case.case_status == case_status)
    if category:
        conditions.append(Case.category == category)

    q = select(Case).order_by(Case.created_at.desc())
    if conditions:
        q = q.where(and_(*conditions))

    res = await db.execute(q)
    cases = res.scalars().all()

    items = []
    for c in cases:
        # Get delivery status from alert_outbox
        out_q = select(AlertOutbox.delivery_status).where(AlertOutbox.case_id == c.id).limit(1)
        out_res = await db.execute(out_q)
        del_status = out_res.scalar_one_or_none() or "CREATED"

        if delivery_status and del_status != delivery_status:
            continue

        trigger_ids = json.loads(c.trigger_message_ids)
        c_time = c.created_at
        if c_time and c_time.tzinfo is None:
            c_time = c_time.replace(tzinfo=timezone.utc)

        items.append(
            CaseListItem(
                id=c.id,
                participant_id=c.participant_id,
                case_status=c.case_status,
                delivery_status=del_status,
                category=c.category,
                trigger_message_count=len(trigger_ids),
                created_at=c_time,
            )
        )

    return items


@router.get("/counsellor/cases/{case_id}", response_model=CaseDetailResponse)
async def get_case_detail(
    case_id: str,
    user: User = Depends(get_current_counsellor),
    db: AsyncSession = Depends(get_db),
):
    """
    Detailed case inspection for counsellor review:
    Shows rule signals, rule version, triggering messages ONLY, check-ins, and summary draft.
    Records CASE_VIEWED audit event.
    STRICT SAFETY RULE: NO classifier outputs in case detail (FR-06).
    """
    q = select(Case).where(Case.id == case_id)
    res = await db.execute(q)
    case = res.scalar_one_or_none()

    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CASE_NOT_FOUND", "message": "Case not found"},
        )

    # Record CASE_VIEWED audit event
    await audit_service.record_event(
        db=db,
        event_type="CASE_VIEWED",
        actor_role="counsellor",
        metadata={"case_id": case.id},
    )

    # Acknowledge case from NEW to IN_REVIEW per Section 10.1 (Counsellor opened or acknowledged it)
    if case.case_status == "NEW":
        await case_service.transition_case(
            db=db,
            case=case,
            to_state="IN_REVIEW",
            actor_role="counsellor",
            reason="Counsellor opened case for review",
        )

    await db.commit()

    # Get participant data key to decrypt triggering messages
    p_q = select(Participant).where(Participant.id == case.participant_id)
    p_res = await db.execute(p_q)
    participant = p_res.scalar_one_or_none()

    raw_data_key = None
    if participant and participant.data_key_encrypted:
        raw_data_key = decrypt_data_key(participant.data_key_encrypted)

    # Get triggering messages
    trigger_ids = json.loads(case.trigger_message_ids)
    msg_q = select(Message).where(Message.id.in_(trigger_ids)).order_by(Message.created_at.asc())
    msg_res = await db.execute(msg_q)
    messages = msg_res.scalars().all()

    trigger_msg_items = []
    for m in messages:
        text = "[Encrypted Content]"
        if raw_data_key:
            try:
                text = decrypt_text(m.body_ciphertext, raw_data_key)
            except Exception:
                text = "[Decryption Error]"
        trigger_msg_items.append(
            TriggerMessageItem(
                id=m.id,
                created_at=m.created_at,
                text=text,
            )
        )

    # Get rule signals from message_analyses (ONLY SAFETY_RULES, NEVER RESEARCH_ML)
    analysis_q = select(MessageAnalysis).where(
        MessageAnalysis.message_id.in_(trigger_ids),
        MessageAnalysis.analysis_kind == "SAFETY_RULES",
    )
    analysis_res = await db.execute(analysis_q)
    analyses = analysis_res.scalars().all()

    rule_signals = []
    rule_version = settings.RULE_SET_VERSION
    for a in analyses:
        rule_version = a.version
        try:
            data = json.loads(a.output_json)
            rule_signals.extend(data.get("signals", []))
        except Exception:
            pass

    # Get participant check-ins
    chk_q = select(Checkin).where(Checkin.participant_id == case.participant_id).order_by(Checkin.created_at.asc())
    chk_res = await db.execute(chk_q)
    checkins = chk_res.scalars().all()

    # Get delivery status
    out_q = select(AlertOutbox.delivery_status).where(AlertOutbox.case_id == case.id).limit(1)
    out_res = await db.execute(out_q)
    del_status = out_res.scalar_one_or_none() or "CREATED"

    # Get case summary if exists
    sum_q = select(CaseSummary).where(CaseSummary.case_id == case.id).limit(1)
    sum_res = await db.execute(sum_q)
    sum_entry = sum_res.scalar_one_or_none()

    summary_dict = None
    if sum_entry:
        summary_dict = {
            "id": sum_entry.id,
            "ai_draft": json.loads(sum_entry.ai_draft_json),
            "human_version": json.loads(sum_entry.human_version_json) if sum_entry.human_version_json else None,
            "review_status": sum_entry.review_status,
            "generator_version": sum_entry.generator_version,
            "created_at": sum_entry.created_at.isoformat(),
        }

    case_created = case.created_at
    if case_created and case_created.tzinfo is None:
        case_created = case_created.replace(tzinfo=timezone.utc)
    case_updated = case.updated_at
    if case_updated and case_updated.tzinfo is None:
        case_updated = case_updated.replace(tzinfo=timezone.utc)

    checkin_items = []
    for c in checkins:
        chk_time = c.created_at
        if chk_time and chk_time.tzinfo is None:
            chk_time = chk_time.replace(tzinfo=timezone.utc)
        checkin_items.append(
            CheckinResponse(
                id=c.id,
                value=c.value,
                skipped=c.skipped,
                scale_version=c.scale_version,
                created_at=chk_time,
            )
        )

    # Get past counsellor review notes
    rev_q = select(CaseReview).where(CaseReview.case_id == case.id).order_by(CaseReview.created_at.desc())
    rev_res = await db.execute(rev_q)
    reviews = rev_res.scalars().all()

    review_items = []
    for r in reviews:
        r_time = r.created_at
        if r_time and r_time.tzinfo is None:
            r_time = r_time.replace(tzinfo=timezone.utc)
        review_items.append(
            CaseReviewItem(
                id=r.id,
                counsellor_id=r.counsellor_id,
                note=r.note,
                action=r.action,
                created_at=r_time,
            )
        )

    return CaseDetailResponse(
        id=case.id,
        participant_id=case.participant_id,
        case_status=case.case_status,
        delivery_status=del_status,
        category=case.category,
        created_at=case_created,
        updated_at=case_updated,
        rule_signals=rule_signals,
        rule_set_version=rule_version,
        trigger_messages=trigger_msg_items,
        checkins=checkin_items,
        summary=summary_dict,
        canonical_case_id=case.canonical_case_id,
        reviews=review_items,
    )


@router.post("/counsellor/cases/{case_id}/summary")
async def generate_summary(
    case_id: str,
    user: User = Depends(get_current_counsellor),
    db: AsyncSession = Depends(get_db),
):
    """
    Generates structured, evidence-linked summary draft for the case.
    Validates schema and source message IDs.
    """
    q = select(Case).where(Case.id == case_id)
    res = await db.execute(q)
    case = res.scalar_one_or_none()

    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CASE_NOT_FOUND", "message": "Case not found"},
        )

    # Fetch participant and decrypt messages
    p_q = select(Participant).where(Participant.id == case.participant_id)
    p_res = await db.execute(p_q)
    participant = p_res.scalar_one_or_none()

    if not participant or participant.deleted_at is not None or not participant.data_key_encrypted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PARTICIPANT_UNAVAILABLE", "message": "Participant data unavailable or deleted"},
        )

    raw_data_key = decrypt_data_key(participant.data_key_encrypted)

    trigger_ids = json.loads(case.trigger_message_ids)
    msg_q = select(Message).where(Message.id.in_(trigger_ids)).order_by(Message.created_at.asc())
    msg_res = await db.execute(msg_q)
    messages = msg_res.scalars().all()

    msg_payloads = []
    for m in messages:
        try:
            text = decrypt_text(m.body_ciphertext, raw_data_key)
        except Exception:
            text = "[Text unavailable]"
        msg_payloads.append({
            "id": m.id,
            "speaker": m.speaker,
            "text": text,
            "created_at": m.created_at,
        })

    # Generate extractive evidence-linked summary
    draft = summary_service.generate_extractive_summary(msg_payloads)

    # Validate schema & evidence pointers
    is_valid, err_msg = summary_service.validate_summary_schema(draft, trigger_ids)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "SUMMARY_VALIDATION_FAILED", "message": err_msg},
        )

    # Save to case_summaries
    sum_q = select(CaseSummary).where(CaseSummary.case_id == case.id)
    sum_res = await db.execute(sum_q)
    existing_sum = sum_res.scalar_one_or_none()

    if existing_sum:
        existing_sum.ai_draft_json = json.dumps(draft)
        existing_sum.generator_version = summary_service.GENERATOR_VERSION
        existing_sum.updated_at = utc_now()
    else:
        new_sum = CaseSummary(
            id=gen_uuid(),
            case_id=case.id,
            ai_draft_json=json.dumps(draft),
            human_version_json=None,
            source_message_ids=json.dumps(draft.get("source_message_ids", [])),
            generator_version=summary_service.GENERATOR_VERSION,
            review_status="DRAFT",
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        db.add(new_sum)

    await db.commit()
    return {"status": "generated", "draft": draft}


@router.put("/counsellor/cases/{case_id}/summary")
async def edit_summary(
    case_id: str,
    body: SummaryEditRequest,
    user: User = Depends(get_current_counsellor),
    db: AsyncSession = Depends(get_db),
):
    """Saves counsellor-edited human version of summary, retaining AI draft."""
    sum_q = select(CaseSummary).where(CaseSummary.case_id == case_id)
    sum_res = await db.execute(sum_q)
    summary_entry = sum_res.scalar_one_or_none()

    if not summary_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "SUMMARY_NOT_FOUND", "message": "Case summary draft not found"},
        )

    summary_entry.human_version_json = json.dumps(body.human_version)
    summary_entry.updated_at = utc_now()
    await db.commit()

    return {"status": "saved", "human_version": body.human_version}


@router.post("/counsellor/cases/{case_id}/summary/approve")
async def review_summary(
    case_id: str,
    body: SummaryApproveRequest,
    user: User = Depends(get_current_counsellor),
    db: AsyncSession = Depends(get_db),
):
    """Approves or rejects the case summary draft."""
    sum_q = select(CaseSummary).where(CaseSummary.case_id == case_id)
    sum_res = await db.execute(sum_q)
    summary_entry = sum_res.scalar_one_or_none()

    if not summary_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "SUMMARY_NOT_FOUND", "message": "Case summary not found"},
        )

    summary_entry.review_status = "APPROVED" if body.decision == "approve" else "REJECTED"
    summary_entry.updated_at = utc_now()

    await audit_service.record_event(
        db=db,
        event_type="SUMMARY_APPROVED" if body.decision == "approve" else "SUMMARY_REJECTED",
        actor_role="counsellor",
        metadata={"case_id": case_id},
    )

    await db.commit()
    return {"status": summary_entry.review_status}


@router.post("/counsellor/cases/{case_id}/review")
async def record_case_review(
    case_id: str,
    body: ReviewNoteRequest,
    user: User = Depends(get_current_counsellor),
    db: AsyncSession = Depends(get_db),
):
    """Records counsellor review note and advances status to ACTION_RECORDED if IN_REVIEW."""
    case_q = select(Case).where(Case.id == case_id)
    case_res = await db.execute(case_q)
    case = case_res.scalar_one_or_none()

    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CASE_NOT_FOUND", "message": "Case not found"},
        )

    review_entry = CaseReview(
        id=gen_uuid(),
        case_id=case_id,
        counsellor_id=user.id,
        note=body.note,
        action=body.action,
        created_at=utc_now(),
    )
    db.add(review_entry)

    # Transition to ACTION_RECORDED if currently NEW or IN_REVIEW
    if case.case_status in ("NEW", "IN_REVIEW"):
        await case_service.transition_case(
            db=db,
            case=case,
            to_state="ACTION_RECORDED",
            actor_role="counsellor",
            reason="Review action recorded",
        )

    await db.commit()
    return {"status": "review_recorded", "action": body.action}


@router.post("/counsellor/cases/{case_id}/transition")
async def transition_case_status(
    case_id: str,
    body: TransitionRequest,
    user: User = Depends(get_current_counsellor),
    db: AsyncSession = Depends(get_db),
):
    """Transitions case status per Section 10.1 state machine."""
    case_q = select(Case).where(Case.id == case_id)
    case_res = await db.execute(case_q)
    case = case_res.scalar_one_or_none()

    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CASE_NOT_FOUND", "message": "Case not found"},
        )

    success, err_msg = await case_service.transition_case(
        db=db,
        case=case,
        to_state=body.to,
        actor_role="counsellor",
        reason=body.reason,
        canonical_case_id=body.canonical_case_id,
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_TRANSITION", "message": err_msg},
        )

    await db.commit()
    return {"status": "transitioned", "new_case_status": case.case_status}


@router.get("/counsellor/cases/{case_id}/audit")
async def get_case_audit_timeline(
    case_id: str,
    user: User = Depends(get_current_counsellor),
    db: AsyncSession = Depends(get_db),
):
    """
    Returns audit events matching this case ID.
    Metadata only, strictly non-identifying.
    """
    q = select(AuditEvent).order_by(AuditEvent.sequence.asc())
    res = await db.execute(q)
    all_events = res.scalars().all()

    case_events = []
    for ev in all_events:
        try:
            meta = json.loads(ev.metadata_json)
            if meta.get("case_id") == case_id:
                case_events.append({
                    "sequence": ev.sequence,
                    "event_type": ev.event_type,
                    "actor_role": ev.actor_role,
                    "metadata": meta,
                    "event_hash": ev.event_hash,
                    "created_at": ev.created_at.isoformat(),
                })
        except Exception:
            pass

    return case_events
