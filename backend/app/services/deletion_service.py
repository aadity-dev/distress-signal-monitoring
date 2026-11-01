import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, update
from backend.app.models.entities import (
    Participant,
    DeletionRequest,
    Session,
    Message,
    Checkin,
    MessageAnalysis,
    Case,
    CaseSummary,
    CaseReview,
    AlertOutbox,
    gen_uuid,
    utc_now,
)
from backend.app.services.audit_service import audit_service

logger = logging.getLogger(__name__)


class DeletionService:
    @staticmethod
    async def request_and_execute_deletion(
        db: AsyncSession, participant_id: str
    ) -> DeletionRequest:
        """
        Executes full deletion workflow according to Section 11.4:
        1. Sets participants.deleted_at immediately.
        2. Cryptographically erases participant data key.
        3. Cascades deletion of messages, analyses, checkins, summaries, cases, reviews, outbox rows, sessions.
        4. Appends DELETION_COMPLETED audit event (actor=system, no participant ID).
        5. Nulls participant_id reference on DeletionRequest and sets status=COMPLETED.
        """
        # Step 1: Mark deleted_at immediately
        p_q = select(Participant).where(Participant.id == participant_id)
        p_res = await db.execute(p_q)
        participant = p_res.scalar_one_or_none()

        req = DeletionRequest(
            id=gen_uuid(),
            participant_id=participant_id,
            status="PENDING",
            requested_at=utc_now(),
        )
        db.add(req)
        await db.flush()

        if participant:
            participant.deleted_at = utc_now()
            # Step 2: Cryptographic erase of the wrapped key
            participant.data_key_encrypted = None
            await db.flush()

        # Step 3: Find all sessions and cases for this participant
        sessions_res = await db.execute(
            select(Session.id).where(Session.participant_id == participant_id)
        )
        session_ids = [s for s in sessions_res.scalars().all()]

        cases_res = await db.execute(
            select(Case.id).where(Case.participant_id == participant_id)
        )
        case_ids = [c for c in cases_res.scalars().all()]

        # Find messages for these sessions
        message_ids = []
        if session_ids:
            messages_res = await db.execute(
                select(Message.id).where(Message.session_id.in_(session_ids))
            )
            message_ids = [m for m in messages_res.scalars().all()]

        # Delete message analyses
        if message_ids:
            await db.execute(
                delete(MessageAnalysis).where(MessageAnalysis.message_id.in_(message_ids))
            )

        # Delete messages
        if session_ids:
            await db.execute(
                delete(Message).where(Message.session_id.in_(session_ids))
            )

        # Delete checkins
        await db.execute(
            delete(Checkin).where(Checkin.participant_id == participant_id)
        )

        # Delete case summaries, reviews, and outbox rows
        if case_ids:
            await db.execute(
                delete(CaseSummary).where(CaseSummary.case_id.in_(case_ids))
            )
            await db.execute(
                delete(CaseReview).where(CaseReview.case_id.in_(case_ids))
            )
            await db.execute(
                delete(AlertOutbox).where(AlertOutbox.case_id.in_(case_ids))
            )
            await db.execute(
                delete(Case).where(Case.id.in_(case_ids))
            )

        # Delete sessions
        if session_ids:
            await db.execute(
                delete(Session).where(Session.id.in_(session_ids))
            )

        # Step 4: Record DELETION_COMPLETED audit event (strict non-identifying payload)
        await audit_service.record_event(
            db=db,
            event_type="DELETION_COMPLETED",
            actor_role="system",
            metadata=None,
        )

        # Step 5: Null participant_id reference and complete request
        req.participant_id = None
        req.status = "COMPLETED"
        req.completed_at = utc_now()

        await db.commit()
        return req


deletion_service = DeletionService()
