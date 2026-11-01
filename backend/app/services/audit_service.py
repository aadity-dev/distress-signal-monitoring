import json
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from backend.app.models.entities import AuditEvent, gen_uuid, utc_now


ALLOWED_AUDIT_KEYS = {
    "event_type",
    "actor_role",
    "case_id",
    "from_state",
    "to_state",
    "rule_set_version",
    "request_id",
}

INITIAL_PREVIOUS_HASH = "0" * 64


def canonical_json(data: Dict[str, Any]) -> str:
    """Produces strict canonical JSON with sorted keys and no whitespace separators."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


def compute_event_hash(previous_hash: str, canonical_payload: str) -> str:
    """Computes SHA-256(previous_hash || canonical_payload)."""
    to_hash = previous_hash + canonical_payload
    return hashlib.sha256(to_hash.encode("utf-8")).hexdigest()


class AuditService:
    @staticmethod
    async def record_event(
        db: AsyncSession,
        event_type: str,
        actor_role: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditEvent:
        """
        Appends an audit event to the hash chain.
        Strictly sanitizes metadata to the allowed fields list.
        """
        clean_metadata: Dict[str, Any] = {
            "event_type": event_type,
            "actor_role": actor_role,
        }

        if metadata:
            for k, v in metadata.items():
                if k in ALLOWED_AUDIT_KEYS and v is not None:
                    clean_metadata[k] = str(v)

        # Get latest event in the chain
        query = select(AuditEvent).order_by(desc(AuditEvent.sequence)).limit(1)
        res = await db.execute(query)
        last_event = res.scalar_one_or_none()

        if last_event is None:
            sequence = 1
            previous_hash = INITIAL_PREVIOUS_HASH
        else:
            sequence = last_event.sequence + 1
            previous_hash = last_event.event_hash

        canonical_payload = canonical_json(clean_metadata)
        event_hash = compute_event_hash(previous_hash, canonical_payload)

        audit_entry = AuditEvent(
            id=gen_uuid(),
            sequence=sequence,
            event_type=event_type,
            actor_role=actor_role,
            metadata_json=canonical_payload,
            previous_hash=previous_hash,
            event_hash=event_hash,
            created_at=utc_now(),
        )
        db.add(audit_entry)
        await db.flush()
        return audit_entry


audit_service = AuditService()
