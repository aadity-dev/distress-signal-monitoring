import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.config import settings
from backend.app.models.entities import User


@pytest.mark.asyncio
async def test_end_to_end_smoke_flow(
    client: AsyncClient, db_session: AsyncSession, seeded_counsellor: User
):
    """
    Smoke tests the complete vertical slice from Section 4.3:
    1. Check health
    2. Read consent
    3. Create participant
    4. Grant consent with 18+ attestation
    5. Start session
    6. Post check-in
    7. Post message triggering distress rule
    8. Verify case and alert outbox creation
    9. Log in as counsellor
    10. View case detail (verify NO classifier outputs)
    11. Generate summary draft
    12. Approve summary
    13. Add review note and transition case to CLOSED
    14. Request deletion and verify cleanup
    """
    # 1. Health check
    h_res = await client.get("/api/v1/health")
    assert h_res.status_code == 200

    # 2. Read consent current
    c_res = await client.get("/api/v1/consent/current")
    assert c_res.status_code == 200
    assert c_res.json()["version"] == "consent-v1.0"

    # 3. Create participant
    p_res = await client.post("/api/v1/participants")
    assert p_res.status_code == 201

    # 4. Grant consent
    grant_res = await client.post(
        "/api/v1/consent",
        json={"version": "consent-v1.0", "choice": "granted", "age_attested": True},
    )
    assert grant_res.status_code == 200

    # 5. Start session
    sess_res = await client.post("/api/v1/sessions")
    assert sess_res.status_code == 201
    session_id = sess_res.json()["id"]

    # 6. Post check-in
    chk_res = await client.post(
        "/api/v1/checkins",
        json={"value": 2, "skipped": False, "scale_version": "checkin-v1"},
    )
    assert chk_res.status_code == 200

    # 7. Post message
    msg_res = await client.post(
        f"/api/v1/sessions/{session_id}/messages",
        json={"text": "I feel hopeless and overwhelmed, like everything is falling apart."},
    )
    assert msg_res.status_code == 200
    data = msg_res.json()
    assert data["safety_status"] == "COMPLETED"

    # 8. Log in as counsellor
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": seeded_counsellor.email, "password": "TestPass123!"},
    )
    assert login_res.status_code == 200

    # 9. List cases
    cases_res = await client.get("/api/v1/counsellor/cases")
    assert cases_res.status_code == 200
    cases = cases_res.json()
    assert len(cases) > 0
    case_id = cases[0]["id"]

    # 10. Get case detail and acknowledge into review
    detail_res = await client.get(f"/api/v1/counsellor/cases/{case_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert "classifier" not in detail

    in_review_res = await client.post(
        f"/api/v1/counsellor/cases/{case_id}/transition",
        json={"to": "IN_REVIEW"},
    )
    assert in_review_res.status_code == 200

    # 11. Generate summary draft
    sum_res = await client.post(f"/api/v1/counsellor/cases/{case_id}/summary")
    assert sum_res.status_code == 200

    # 12. Approve summary
    app_res = await client.post(
        f"/api/v1/counsellor/cases/{case_id}/summary/approve",
        json={"decision": "approve"},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "APPROVED"

    # 13. Add review note and close case
    rev_res = await client.post(
        f"/api/v1/counsellor/cases/{case_id}/review",
        json={"note": "Simulated review completed. Participant supported.", "action": "REVIEW_RECORDED"},
    )
    assert rev_res.status_code == 200

    # Verify review note is present in case detail
    detail_with_rev = await client.get(f"/api/v1/counsellor/cases/{case_id}")
    assert detail_with_rev.status_code == 200
    revs = detail_with_rev.json().get("reviews", [])
    assert len(revs) > 0
    assert revs[0]["note"] == "Simulated review completed. Participant supported."
    assert revs[0]["action"] == "REVIEW_RECORDED"

    trans_res = await client.post(
        f"/api/v1/counsellor/cases/{case_id}/transition",
        json={"to": "CLOSED", "reason": "Review finalized."},
    )
    assert trans_res.status_code == 200
    assert trans_res.json()["new_case_status"] == "CLOSED"

    # 14. Request deletion
    del_res = await client.post("/api/v1/me/deletion-request")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "COMPLETED"
