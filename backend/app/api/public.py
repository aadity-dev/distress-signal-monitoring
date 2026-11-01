from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from backend.app.db.session import get_db
from backend.app.core.config import settings
from backend.app.core.security import (
    generate_data_key,
    encrypt_data_key,
    generate_opaque_token,
)
from backend.app.models.entities import Participant, gen_uuid, utc_now
from backend.app.schemas.schemas import (
    CurrentConsentResponse,
    ParticipantResponse,
)

router = APIRouter(tags=["public"])


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    """Liveness check and DB reachability. No version strings disclosed."""
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception:
        return Response(
            content='{"status": "database_unavailable"}',
            media_type="application/json",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


@router.get("/consent/current", response_model=CurrentConsentResponse)
async def get_current_consent():
    """Current versioned consent text and disclaimer."""
    disclaimer = (
        "This is an academic demonstration using synthetic data. It is not monitored "
        "by a real counsellor and cannot provide emergency help, diagnosis, or treatment. "
        "Do not enter real personal or traumatic information. In an immediate emergency, "
        "contact the appropriate emergency service in your location."
    )
    consent_text = (
        "I understand that this prototype is an experimental academic tool intended for "
        "demonstrating longitudinal distress signal monitoring using synthetic data. "
        "I attest that I am 18 years of age or older. I understand that all counsellor reviews "
        "and alert queues are simulated, and that I can stop participation or request deletion "
        "of my demo data at any time."
    )
    return CurrentConsentResponse(
        version="consent-v1.0",
        text=consent_text,
        disclaimer=disclaimer,
    )


@router.post("/participants", response_model=ParticipantResponse, status_code=status.HTTP_201_CREATED)
async def create_participant(
    response: Response, db: AsyncSession = Depends(get_db)
):
    """
    Creates a new pseudonymous participant.
    Generates a per-participant 256-bit AES data key encrypted under the master key.
    Sets HttpOnly, Secure, SameSite=Strict cookie with opaque session token.
    """
    participant_id = gen_uuid()
    session_token = generate_opaque_token()

    # Envelope encryption setup
    raw_data_key = generate_data_key()
    encrypted_data_key = encrypt_data_key(raw_data_key)
    data_key_id = gen_uuid()

    participant = Participant(
        id=participant_id,
        session_token=session_token,
        data_key_id=data_key_id,
        data_key_encrypted=encrypted_data_key,
        created_at=utc_now(),
    )
    db.add(participant)
    await db.commit()
    await db.refresh(participant)

    # Set HttpOnly session cookie
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=session_token,
        httponly=True,
        secure=False if settings.APP_ENV == "development" else True,
        samesite="lax" if settings.APP_ENV == "development" else "strict",
        path="/",
    )

    return ParticipantResponse(
        id=participant.id,
        created_at=participant.created_at,
    )
