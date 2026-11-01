import uuid
from typing import Optional, Tuple
from fastapi import Request, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from backend.app.core.config import settings
from backend.app.db.session import get_db
from backend.app.models.entities import Participant, ConsentRecord, User
from backend.app.services.audit_service import audit_service


async def get_current_participant(
    request: Request, db: AsyncSession = Depends(get_db)
) -> Participant:
    """
    Extracts participant session token from HttpOnly cookie or X-Session-Token header.
    Validates that participant exists and is not deleted.
    Returns 404 if invalid or deleted (per Section 12.1).
    """
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not token:
        token = request.headers.get("X-Session-Token")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PARTICIPANT_NOT_FOUND", "message": "Participant session not found"},
        )

    q = select(Participant).where(
        Participant.session_token == token,
        Participant.deleted_at.is_(None),
    )
    res = await db.execute(q)
    participant = res.scalar_one_or_none()

    if not participant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PARTICIPANT_NOT_FOUND", "message": "Participant session not found or deleted"},
        )

    return participant


async def require_active_consent(
    participant: Participant = Depends(get_current_participant),
    db: AsyncSession = Depends(get_db),
) -> Tuple[Participant, ConsentRecord]:
    """
    Verifies that participant has an active granted consent with age_attested=True.
    Raises 409 CONSENT_REQUIRED if consent is missing, declined, or withdrawn.
    """
    q = (
        select(ConsentRecord)
        .where(ConsentRecord.participant_id == participant.id)
        .order_by(desc(ConsentRecord.created_at))
        .limit(1)
    )
    res = await db.execute(q)
    consent = res.scalar_one_or_none()

    if not consent or consent.choice != "granted" or not consent.age_attested:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "CONSENT_REQUIRED",
                "message": "Active 18+ consent is required before performing this operation.",
            },
        )

    return participant, consent


async def get_current_counsellor(
    request: Request, db: AsyncSession = Depends(get_db)
) -> User:
    """
    Authenticates counsellor via cookie or Bearer token.
    """
    token = request.cookies.get(settings.COUNSELLOR_COOKIE_NAME)
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Counsellor authentication required"},
        )

    # In our demo, counsellor token is the user ID or session token
    q = select(User).where(User.id == token, User.disabled_at.is_(None))
    res = await db.execute(q)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Invalid or expired counsellor credentials"},
        )

    return user
