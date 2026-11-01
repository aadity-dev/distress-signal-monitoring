from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List, Dict, Any
from datetime import datetime


# Standard Error Envelope
class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


# Public & Consent
class CurrentConsentResponse(BaseModel):
    version: str
    text: str
    disclaimer: str


class ConsentCreateRequest(BaseModel):
    version: str
    choice: str  # granted, declined
    age_attested: bool

    @field_validator("choice")
    @classmethod
    def validate_choice(cls, v):
        if v not in ("granted", "declined"):
            raise ValueError("choice must be 'granted' or 'declined'")
        return v


class ConsentResponse(BaseModel):
    status: str
    version: str
    choice: str
    age_attested: bool
    created_at: datetime


# Participant
class ParticipantResponse(BaseModel):
    id: str
    created_at: datetime


# Sessions
class SessionResponse(BaseModel):
    id: str
    participant_id: str
    started_at: datetime
    ended_at: Optional[datetime] = None


# Messages
class MessageCreateRequest(BaseModel):
    text: str = Field(..., max_length=2000, min_length=1)


class MessageItem(BaseModel):
    id: str
    speaker: str
    text: str
    created_at: datetime


class MessagePostResponse(BaseModel):
    message: MessageItem
    reply: MessageItem
    safety_status: str


# Review Request
class ReviewRequestResponse(BaseModel):
    case_id: str
    category: str
    status: str
    message: str


# Check-in
class CheckinCreateRequest(BaseModel):
    value: Optional[int] = None
    skipped: bool = False
    scale_version: str = "checkin-v1"

    @model_validator(mode="after")
    def validate_checkin(self) -> "CheckinCreateRequest":
        if self.skipped:
            if self.value is not None:
                raise ValueError("skipped checkin must have value null")
        else:
            if self.value is None or self.value < 1 or self.value > 5:
                raise ValueError("non-skipped checkin must have value between 1 and 5")
        return self


class CheckinResponse(BaseModel):
    id: str
    value: Optional[int]
    skipped: bool
    scale_version: str
    created_at: datetime


class CheckinHistoryResponse(BaseModel):
    observations: List[CheckinResponse]
    total_count: int
    valid_count: int
    change_indicator: Optional[str] = None


# Deletion
class DeletionRequestResponse(BaseModel):
    id: str
    status: str
    requested_at: datetime
    completed_at: Optional[datetime] = None


# Counsellor Auth
class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    token: str
    role: str
    email: str


# Cases
class CaseListItem(BaseModel):
    id: str
    participant_id: str
    case_status: str
    delivery_status: str
    category: str
    trigger_message_count: int
    created_at: datetime


class TriggerMessageItem(BaseModel):
    id: str
    created_at: datetime
    text: str


class CaseReviewItem(BaseModel):
    id: str
    counsellor_id: str
    note: str
    action: str
    created_at: datetime


class CaseDetailResponse(BaseModel):
    id: str
    participant_id: str
    case_status: str
    delivery_status: str
    category: str
    created_at: datetime
    updated_at: datetime
    rule_signals: List[Dict[str, Any]]
    rule_set_version: str
    trigger_messages: List[TriggerMessageItem]
    checkins: List[CheckinResponse]
    summary: Optional[Dict[str, Any]] = None
    canonical_case_id: Optional[str] = None
    reviews: List[CaseReviewItem] = []


class TransitionRequest(BaseModel):
    to: str
    reason: Optional[str] = None
    canonical_case_id: Optional[str] = None


class ReviewNoteRequest(BaseModel):
    note: str
    action: str = "REVIEW_RECORDED"


# Summary
class SummaryClaimItem(BaseModel):
    point: str
    source_message_ids: List[str]


class TimelineItem(BaseModel):
    timestamp: str
    event: str
    source_message_ids: List[str]


class SummaryDraftSchema(BaseModel):
    summary_points: List[SummaryClaimItem]
    participant_reported_themes: List[str]
    timeline: List[TimelineItem]
    uncertainties: List[str]
    source_message_ids: List[str]
    generated_at: str
    generator_version: str
    is_fallback: bool = False


class SummaryApproveRequest(BaseModel):
    decision: str  # approve, reject
    reason: Optional[str] = None

    @field_validator("decision")
    @classmethod
    def validate_decision(cls, v):
        if v not in ("approve", "reject"):
            raise ValueError("decision must be 'approve' or 'reject'")
        return v


class SummaryEditRequest(BaseModel):
    human_version: Dict[str, Any]


# Research
class ModelInfoResponse(BaseModel):
    model_id: str
    architecture: str
    datasets: List[Dict[str, str]]
    metrics: Dict[str, Any]
    disclaimer: str


class ClassifyRequest(BaseModel):
    text: str = Field(..., max_length=2000, min_length=1)


class ClassifyResponse(BaseModel):
    dataset_label_estimate: str
    confidence_estimates: Dict[str, float]
    latency_ms: float
    notice: str
