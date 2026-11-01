import json
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from backend.app.models.entities import Case, AlertOutbox, gen_uuid, utc_now
from backend.app.services.audit_service import audit_service


VALID_CASE_TRANSITIONS = {
    "NEW": {"NEW", "IN_REVIEW", "ACTION_RECORDED", "DUPLICATE", "CANCELLED"},
    "IN_REVIEW": {"IN_REVIEW", "ACTION_RECORDED", "CLOSED", "DUPLICATE", "CANCELLED"},
    "ACTION_RECORDED": {"ACTION_RECORDED", "CLOSED", "CANCELLED"},
    "CLOSED": {"CLOSED"},
    "DUPLICATE": {"DUPLICATE"},
    "CANCELLED": {"CANCELLED"},
}


class CaseService:
    @staticmethod
    async def create_or_dedupe_case(
        db: AsyncSession,
        participant_id: str,
        category: str,
        trigger_message_id: str,
        actor_role: str = "system",
    ) -> Tuple[Case, bool]:
        """
        Creates a new simulated case or dedupes into an existing active case within a 2-hour window.
        Inserts case and alert_outbox entry in the current transaction.
        Returns (case, is_new).
        """
        dedupe_key = f"{participant_id}:{category}"

        # Look for active case with same dedupe_key created within last 2 hours
        two_hours_ago = datetime.now(timezone.utc) - timedelta(hours=2)
        q = select(Case).where(
            and_(
                Case.participant_id == participant_id,
                Case.category == category,
                Case.case_status.in_(["NEW", "IN_REVIEW"]),
                Case.created_at >= two_hours_ago,
            )
        )
        res = await db.execute(q)
        existing_case = res.scalars().first()

        if existing_case:
            # Append message ID to existing case evidence
            current_ids = json.loads(existing_case.trigger_message_ids)
            if trigger_message_id not in current_ids:
                current_ids.append(trigger_message_id)
                existing_case.trigger_message_ids = json.dumps(current_ids)
                existing_case.updated_at = utc_now()
                await db.flush()
            return existing_case, False

        # Create new case
        new_case_id = gen_uuid()
        case = Case(
            id=new_case_id,
            participant_id=participant_id,
            case_status="NEW",
            category=category,
            trigger_message_ids=json.dumps([trigger_message_id]),
            dedupe_key=dedupe_key,
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        db.add(case)

        # In the exact same transaction, create alert_outbox row with delivery_status = CREATED
        outbox_entry = AlertOutbox(
            id=gen_uuid(),
            case_id=new_case_id,
            delivery_status="CREATED",
            attempt_count=0,
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        db.add(outbox_entry)

        # Record audit event (allowed metadata only: case_id, to_state)
        await audit_service.record_event(
            db=db,
            event_type="CASE_CREATED",
            actor_role=actor_role,
            metadata={"case_id": new_case_id, "to_state": "NEW"},
        )

        await db.flush()
        return case, True

    @staticmethod
    async def transition_case(
        db: AsyncSession,
        case: Case,
        to_state: str,
        actor_role: str = "counsellor",
        reason: Optional[str] = None,
        canonical_case_id: Optional[str] = None,
    ) -> Tuple[bool, str]:
        """
        Validates and executes a case_status state transition per Section 10.1.
        """
        current_state = case.case_status
        if current_state == to_state:
            return True, ""

        allowed_targets = VALID_CASE_TRANSITIONS.get(current_state, set())

        if to_state not in allowed_targets:
            return False, f"Invalid transition from {current_state} to {to_state}."

        if to_state in ("CLOSED", "CANCELLED") and not reason:
            return False, f"Reason is required when transitioning to {to_state}."

        if to_state == "DUPLICATE" and not canonical_case_id:
            return False, "canonical_case_id is required when marking a case DUPLICATE."

        from_state = current_state
        case.case_status = to_state
        case.updated_at = utc_now()
        if canonical_case_id:
            case.canonical_case_id = canonical_case_id

        await audit_service.record_event(
            db=db,
            event_type="CASE_TRANSITION",
            actor_role=actor_role,
            metadata={
                "case_id": case.id,
                "from_state": from_state,
                "to_state": to_state,
            },
        )
        await db.flush()
        return True, ""


case_service = CaseService()
