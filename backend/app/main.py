import uuid
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.core.security import hash_password
from backend.app.db.session import Base, sync_engine, AsyncSessionLocal
from backend.app.models.entities import User, gen_uuid, utc_now
from backend.app.api.public import router as public_router
from backend.app.api.participant import router as participant_router
from backend.app.api.counsellor import router as counsellor_router
from backend.app.api.research import router as research_router
from sqlalchemy import select

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables automatically on startup for local demo
    logger.info("Initializing database schema...")
    Base.metadata.create_all(bind=sync_engine)

    # Seed default counsellor if not exists
    async with AsyncSessionLocal() as session:
        q = select(User).where(User.email == settings.SEED_COUNSELLOR_EMAIL.lower())
        res = await session.execute(q)
        existing = res.scalar_one_or_none()
        if not existing:
            counsellor = User(
                id=gen_uuid(),
                role="counsellor",
                email=settings.SEED_COUNSELLOR_EMAIL.lower(),
                password_hash=hash_password(settings.SEED_COUNSELLOR_PASSWORD),
                created_at=utc_now(),
            )
            session.add(counsellor)
            await session.commit()
            logger.info("Seeded counsellor account: %s", settings.SEED_COUNSELLOR_EMAIL)

    yield
    logger.info("Shutting down application...")


app = FastAPI(
    title=settings.APP_NAME,
    description="Academic research prototype for longitudinal distress signal monitoring and simulated human case review.",
    version="3.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Standard Error Envelope Handler (Section 12.1)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    req_id = str(uuid.uuid4())
    logger.error("Unhandled exception [req_id=%s]: %s", req_id, exc, exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An internal server error occurred.",
                "request_id": req_id,
            }
        },
    )


# API Routes with /api/v1 prefix
app.include_router(public_router, prefix="/api/v1")
app.include_router(participant_router, prefix="/api/v1")
app.include_router(counsellor_router, prefix="/api/v1")
app.include_router(research_router, prefix="/api/v1")
