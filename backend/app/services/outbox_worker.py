import logging
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from backend.app.models.entities import AlertOutbox, Case, Participant, utc_now
from backend.app.services.audit_service import audit_service

logger = logging.getLogger(__name__)


class OutboxWorker:
    @staticmethod
    async def process_pending_outbox_events(db: AsyncSession) -> int:
        """
        Processes pending alert outbox items idempotently.
        Ensures participant is not deleted before delivering.
        Advances state: CREATED -> QUEUED -> DELIVERED_TO_DEMO_QUEUE.
        """
        q = select(AlertOutbox).where(
            AlertOutbox.delivery_status.in_(["CREATED", "QUEUED", "RETRY_PENDING"])
        ).limit(50)
        res = await db.execute(q)
        items: List[AlertOutbox] = res.scalars().all()

        processed_count = 0
        for item in items:
            # Join with Case and Participant to verify deletion state
            case_q = select(Case).where(Case.id == item.case_id)
            case_res = await db.execute(case_q)
            case = case_res.scalar_one_or_none()

            if not case:
                item.delivery_status = "DELIVERY_FAILED"
                item.last_error_code = "CASE_NOT_FOUND"
                item.updated_at = utc_now()
                continue

            # Verify participant is not deleted (Section 11.4 step 3)
            p_q = select(Participant).where(Participant.id == case.participant_id)
            p_res = await db.execute(p_q)
            participant = p_res.scalar_one_or_none()

            if not participant or participant.deleted_at is not None:
                # Cancel job immediately
                item.delivery_status = "DELIVERY_FAILED"
                item.last_error_code = "PARTICIPANT_DELETED"
                item.updated_at = utc_now()
                continue

            from_state = item.delivery_status
            item.attempt_count += 1
            item.delivery_status = "DELIVERED_TO_DEMO_QUEUE"
            item.updated_at = utc_now()

            # Record non-identifying audit event
            await audit_service.record_event(
                db=db,
                event_type="OUTBOX_DELIVERED",
                actor_role="system",
                metadata={
                    "case_id": item.case_id,
                    "from_state": from_state,
                    "to_state": "DELIVERED_TO_DEMO_QUEUE",
                },
            )
            processed_count += 1

        if processed_count > 0:
            await db.commit()

        return processed_count


outbox_worker = OutboxWorker()
