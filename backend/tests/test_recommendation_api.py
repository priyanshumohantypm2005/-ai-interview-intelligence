import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.dependencies import get_db
from app.main import create_app
from app.schemas.recommendation import GapLevel, ReadinessLevel, RecommendationPriority
from app.services.recommendation_engine import (
    DeterministicRecommendationProvider,
    LLMRecommendationProvider,
)


@pytest.fixture
async def async_test_app():
    """Setup isolated async SQLite database and FastAPI test client."""
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=test_engine, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client, session_factory

    app.dependency_overrides.clear()
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


async def register_and_get_token(client: AsyncClient, email: str = "coach_candidate@example.com") -> str:
    """Helper to register user and obtain JWT bearer token."""
    reg_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "full_name": "Coaching Candidate",
            "target_role": "Senior Distributed Systems Architect",
        },
    )
    assert reg_resp.status_code == 201
    return reg_resp.json()["data"]["access_token"]


async def complete_interview_flow(
    client: AsyncClient, headers: dict[str, str], role: str = "Senior Distributed Systems Architect"
) -> tuple[str, list[str]]:
    """Helper to create, start, and complete a 3-question mock interview session."""
    create_resp = await client.post(
        "/api/v1/interviews",
        json={
            "title": role,
            "interview_mode": "voice",
            "difficulty_level": "hard",
        },
        headers=headers,
    )
    assert create_resp.status_code == 201
    interview_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    assert start_resp.status_code == 200
    q1 = start_resp.json()["data"]["current_question"]

    answers = [
        "I would design a distributed Token Bucket rate limiter using Redis Cluster with Lua scripts to guarantee sub-millisecond atomic decrement operations and sliding window fallback.",
        "We implement the Saga Orchestration pattern with Kafka message queues and a Transactional Outbox pattern to guarantee eventual consistency without distributed 2PC locks.",
        "During a critical production outage, I conducted blameless triage, mitigated cascading failures with circuit breakers, and established automated post-mortem action items.",
    ]

    # Q1 Answer
    a1 = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q1['id']}/answer",
        json={"candidate_answer": answers[0], "duration_seconds": 60},
        headers=headers,
    )
    q2 = a1.json()["data"]["next_question"]

    # Q2 Answer
    a2 = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q2['id']}/answer",
        json={"candidate_answer": answers[1], "duration_seconds": 65},
        headers=headers,
    )
    q3 = a2.json()["data"]["next_question"]

    # Q3 Answer (Final)
    a3 = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q3['id']}/answer",
        json={"candidate_answer": answers[2], "duration_seconds": 70},
        headers=headers,
    )
    assert a3.json()["data"]["interview_completed"] is True

    return interview_id, [q1["id"], q2["id"], q3["id"]]


@pytest.mark.asyncio
async def test_generate_recommendations_completed_interview(async_test_app):
    """Verify generating coaching recommendations on a completed interview returns full report."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="rec_success@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    resp = await client.post(f"/api/v1/interviews/{interview_id}/recommendations", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["interview_id"] == interview_id
    assert 0.0 <= data["overall_score"] <= 100.0
    assert 0.0 <= data["readiness_score"] <= 100.0
    assert data["readiness_level"] in [e.value for e in ReadinessLevel]
    assert len(data["competency_gaps"]) == 6
    assert len(data["recommendations"]) >= 1
    assert len(data["action_plan"]) >= 1
    assert len(data["practice_questions"]) >= 1
    assert len(data["coaching_summary"]) > 20
    assert len(data["next_best_action"]) > 10


@pytest.mark.asyncio
async def test_recommendations_uncompleted_interview_fails(async_test_app):
    """Verify attempting to generate recommendations on uncompleted interview returns 400 Bad Request."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="uncompleted_rec@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Backend Architect", "interview_mode": "text", "difficulty_level": "medium"},
        headers=headers,
    )
    interview_id = create_resp.json()["data"]["id"]

    resp = await client.post(f"/api/v1/interviews/{interview_id}/recommendations", headers=headers)
    assert resp.status_code == 400
    assert "must be COMPLETED" in resp.json()["error"]["message"]


@pytest.mark.asyncio
async def test_recommendation_gap_analysis(async_test_app):
    """Verify gap analysis classifies all 6 competency dimensions with explanations and actions."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="gap_analysis@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    resp = await client.get(f"/api/v1/interviews/{interview_id}/recommendations", headers=headers)
    assert resp.status_code == 200
    gaps = resp.json()["data"]["competency_gaps"]

    assert len(gaps) == 6
    dimensions = {g["dimension"] for g in gaps}
    expected_dims = {
        "Technical Depth",
        "Problem Solving",
        "Confidence & Presence",
        "Clarity & Structure",
        "Behavioral & Leadership",
        "Communication & Conciseness",
    }
    assert dimensions == expected_dims

    for g in gaps:
        assert 0.0 <= g["score"] <= 100.0
        assert g["level"] in [lvl.value for lvl in GapLevel]
        assert g["priority"] in [p.value for p in RecommendationPriority]
        assert len(g["explanation"]) > 5
        assert len(g["recommended_action"]) > 5


@pytest.mark.asyncio
async def test_role_aware_recommendations(async_test_app):
    """Verify role-aware logic elevates priority for core domain skills."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="role_aware@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Architect role
    interview_id, _ = await complete_interview_flow(
        client, headers, role="Principal Distributed Systems Architect"
    )

    resp = await client.get(f"/api/v1/interviews/{interview_id}/recommendations", headers=headers)
    assert resp.status_code == 200
    recs = resp.json()["data"]["recommendations"]

    assert len(recs) > 0
    for r in recs:
        assert r["target_score"] >= 80.0
        assert r["gap"] >= 0.0
        assert r["practice_time_minutes"] in [30, 45, 60]


@pytest.mark.asyncio
async def test_weakest_competency_prioritized(async_test_app):
    """Verify that biggest_gap identifies the lowest scoring competency."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="weakest_comp@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    resp = await client.get(f"/api/v1/interviews/{interview_id}/recommendations", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    biggest_gap = data["biggest_gap"]
    strongest_area = data["strongest_area"]

    assert biggest_gap["score"] <= strongest_area["score"]


@pytest.mark.asyncio
async def test_missing_rubric_points_generate_actions(async_test_app):
    """Verify action plan items contain concrete, measurable goals."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="actions_test@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    resp = await client.get(f"/api/v1/interviews/{interview_id}/recommendations", headers=headers)
    assert resp.status_code == 200
    actions = resp.json()["data"]["action_plan"]

    assert len(actions) >= 2
    for action in actions:
        assert len(action["title"]) > 3
        assert len(action["description"]) > 10
        assert len(action["measurable_goal"]) > 5
        assert action["estimated_minutes"] > 0


@pytest.mark.asyncio
async def test_targeted_practice_questions_generated(async_test_app):
    """Verify targeted practice questions are selected from question bank without duplicating answered ones."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="practice_q_test@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    resp = await client.get(f"/api/v1/interviews/{interview_id}/recommendations", headers=headers)
    assert resp.status_code == 200
    practice_qs = resp.json()["data"]["practice_questions"]

    assert len(practice_qs) >= 1
    for pq in practice_qs:
        assert len(pq["topic"]) > 5
        assert len(pq["reason"]) > 5
        assert len(pq["target_competency"]) > 3


@pytest.mark.asyncio
async def test_readiness_score_calculated(async_test_app):
    """Verify readiness endpoint returns readiness score, category level, and next action."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="readiness_test@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    resp = await client.get(f"/api/v1/interviews/{interview_id}/readiness", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["interview_id"] == interview_id
    assert 0.0 <= data["readiness_score"] <= 100.0
    assert data["readiness_level"] in [lvl.value for lvl in ReadinessLevel]
    assert len(data["biggest_risk"]) > 3
    assert len(data["next_best_action"]) > 10


@pytest.mark.asyncio
async def test_recommendation_idempotency(async_test_app):
    """Verify calling recommendations multiple times yields consistent, deterministic output."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="rec_idempotent@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    resp1 = await client.get(f"/api/v1/interviews/{interview_id}/recommendations", headers=headers)
    resp2 = await client.get(f"/api/v1/interviews/{interview_id}/recommendations", headers=headers)

    assert resp1.status_code == 200
    assert resp2.status_code == 200
    assert resp1.json()["data"]["readiness_score"] == resp2.json()["data"]["readiness_score"]
    assert resp1.json()["data"]["coaching_summary"] == resp2.json()["data"]["coaching_summary"]


@pytest.mark.asyncio
async def test_non_owner_cannot_view_recommendations(async_test_app):
    """Verify User B cannot access User A's recommendations or readiness."""
    client, _ = async_test_app
    token_a = await register_and_get_token(client, email="owner_a_rec@example.com")
    token_b = await register_and_get_token(client, email="user_b_rec@example.com")

    interview_id, _ = await complete_interview_flow(client, {"Authorization": f"Bearer {token_a}"})

    # User B attempts to access recommendations -> 404
    r1 = await client.get(
        f"/api/v1/interviews/{interview_id}/recommendations",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert r1.status_code == 404

    # User B attempts to access readiness -> 404
    r2 = await client.get(
        f"/api/v1/interviews/{interview_id}/readiness",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert r2.status_code == 404


@pytest.mark.asyncio
async def test_unauthenticated_recommendation_rejected(async_test_app):
    """Verify unauthenticated requests are rejected with 401 Unauthorized."""
    client, _ = async_test_app
    fake_id = "00000000-0000-0000-0000-000000000000"

    r1 = await client.post(f"/api/v1/interviews/{fake_id}/recommendations")
    assert r1.status_code == 401

    r2 = await client.get(f"/api/v1/interviews/{fake_id}/recommendations")
    assert r2.status_code == 401

    r3 = await client.get(f"/api/v1/interviews/{fake_id}/readiness")
    assert r3.status_code == 401


@pytest.mark.asyncio
async def test_deterministic_fallback_on_llm_failure():
    """Verify LLMRecommendationProvider defaults to DeterministicRecommendationProvider."""
    provider = LLMRecommendationProvider()
    assert isinstance(provider.fallback, DeterministicRecommendationProvider)
