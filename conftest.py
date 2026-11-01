import os
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from backend.app.core.config import settings
from backend.app.db.session import Base, get_db
from backend.app.main import app
from backend.app.core.security import (
    generate_data_key,
    encrypt_data_key,
    generate_opaque_token,
    hash_password,
)
from backend.app.models.entities import User, Participant, ConsentRecord, gen_uuid, utc_now

# Use isolated in-memory or file SQLite database for testing
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
)

TestAsyncSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest_asyncio.fixture(scope="function")
async def db_session():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestAsyncSessionLocal() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def seeded_counsellor(db_session: AsyncSession) -> User:
    counsellor = User(
        id=gen_uuid(),
        role="counsellor",
        email="testcounsellor@demo.local",
        password_hash=hash_password("TestPass123!"),
        created_at=utc_now(),
    )
    db_session.add(counsellor)
    await db_session.commit()
    await db_session.refresh(counsellor)
    return counsellor


@pytest_asyncio.fixture(scope="function")
async def consented_participant(db_session: AsyncSession) -> tuple[Participant, str]:
    raw_key = generate_data_key()
    enc_key = encrypt_data_key(raw_key)
    session_token = generate_opaque_token()

    participant = Participant(
        id=gen_uuid(),
        session_token=session_token,
        data_key_id=gen_uuid(),
        data_key_encrypted=enc_key,
        created_at=utc_now(),
    )
    db_session.add(participant)
    await db_session.flush()

    consent = ConsentRecord(
        id=gen_uuid(),
        participant_id=participant.id,
        version="consent-v1.0",
        choice="granted",
        age_attested=True,
        created_at=utc_now(),
    )
    db_session.add(consent)
    await db_session.commit()
    await db_session.refresh(participant)

    return participant, session_token
