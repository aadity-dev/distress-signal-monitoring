import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    DateTime,
    Text,
    Index,
)
from backend.app.db.session import Base


def utc_now():
    return datetime.now(timezone.utc)


def gen_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    role = Column(String(50), nullable=False, default="counsellor")
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    disabled_at = Column(DateTime(timezone=True), nullable=True)


class Participant(Base):
    __tablename__ = "participants"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    session_token = Column(String(128), unique=True, nullable=False, index=True)
    data_key_id = Column(String(36), nullable=False, default=gen_uuid)
    data_key_encrypted = Column(Text, nullable=True)  # Nullable for cryptographic erasure
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    participant_id = Column(String(36), nullable=False, index=True)
    version = Column(String(50), nullable=False)
    choice = Column(String(20), nullable=False)  # granted, declined, withdrawn
    age_attested = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Session(Base):
    __tablename__ = "sessions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    participant_id = Column(String(36), nullable=False, index=True)
    started_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    ended_at = Column(DateTime(timezone=True), nullable=True)


class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    session_id = Column(String(36), nullable=False, index=True)
    speaker = Column(String(20), nullable=False)  # participant, system
    body_ciphertext = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    idempotency_key = Column(String(128), nullable=True, index=True)


class Checkin(Base):
    __tablename__ = "checkins"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    participant_id = Column(String(36), nullable=False, index=True)
    value = Column(Integer, nullable=True)  # 1 to 5, or NULL if skipped
    skipped = Column(Boolean, nullable=False, default=False)
    scale_version = Column(String(50), nullable=False, default="checkin-v1")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class MessageAnalysis(Base):
    __tablename__ = "message_analyses"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    message_id = Column(String(36), nullable=False, index=True)
    analysis_kind = Column(String(50), nullable=False)  # SAFETY_RULES, RESEARCH_ML
    version = Column(String(50), nullable=False)
    output_json = Column(Text, nullable=False)
    analysis_status = Column(String(50), nullable=False)  # COMPLETED, FAILED, UNCERTAIN
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Case(Base):
    __tablename__ = "cases"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    participant_id = Column(String(36), nullable=False, index=True)
    case_status = Column(String(50), nullable=False, default="NEW")  # NEW, IN_REVIEW, ACTION_RECORDED, CLOSED, DUPLICATE, CANCELLED
    category = Column(String(100), nullable=False)
    trigger_message_ids = Column(Text, nullable=False)  # JSON array of message UUIDs
    dedupe_key = Column(String(255), nullable=True, index=True)
    canonical_case_id = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class CaseSummary(Base):
    __tablename__ = "case_summaries"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    case_id = Column(String(36), unique=True, nullable=False, index=True)
    ai_draft_json = Column(Text, nullable=False)
    human_version_json = Column(Text, nullable=True)
    source_message_ids = Column(Text, nullable=False)  # JSON array of message UUIDs
    generator_version = Column(String(50), nullable=False)
    review_status = Column(String(50), nullable=False, default="DRAFT")  # DRAFT, APPROVED, REJECTED
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class CaseReview(Base):
    __tablename__ = "case_reviews"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    case_id = Column(String(36), nullable=False, index=True)
    counsellor_id = Column(String(36), nullable=False)
    note = Column(Text, nullable=False)
    action = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class AlertOutbox(Base):
    __tablename__ = "alert_outbox"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    case_id = Column(String(36), nullable=False, index=True)
    delivery_status = Column(String(50), nullable=False, default="CREATED")  # CREATED, QUEUED, DELIVERED_TO_DEMO_QUEUE, DELIVERY_FAILED, RETRY_PENDING
    attempt_count = Column(Integer, nullable=False, default=0)
    last_error_code = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class DeletionRequest(Base):
    __tablename__ = "deletion_requests"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    participant_id = Column(String(36), nullable=True, index=True)  # Nulled upon completion
    status = Column(String(50), nullable=False, default="PENDING")  # PENDING, COMPLETED, FAILED
    requested_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    sequence = Column(Integer, primary_key=False, nullable=False, index=True)
    event_type = Column(String(100), nullable=False)
    actor_role = Column(String(50), nullable=False)  # participant, counsellor, system, anonymous
    metadata_json = Column(Text, nullable=False)  # Allowed fields only
    previous_hash = Column(String(64), nullable=False)
    event_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


# Index on audit sequence for fast hash verification
Index("ix_audit_events_seq", AuditEvent.sequence)
