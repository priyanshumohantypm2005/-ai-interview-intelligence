import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.dependencies import get_db
from app.main import create_app
from app.schemas.analytics import TrendDirection, WeaknessSeverity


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


async def register_and_get_token(client: AsyncClient, email: str = "analytics_user@example.com") -> str:
    """Helper to register user and obtain JWT bearer token."""
    reg_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "full_name": "Analytics Candidate",
            "target_role": "Senior Distributed Systems Architect",
        },
    )
    assert reg_resp.status_code == 201
    return reg_resp.json()["data"]["access_token"]


async def complete_mock_interview(
    client: AsyncClient,
    headers: dict[str, str],
    role: str = "Senior Distributed Systems Architect",
    answer_quality: str = "strong",
) -> str:
    """Helper to create, answer, and complete an interview session."""
    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": role, "interview_mode": "voice", "difficulty_level": "hard"},
        headers=headers,
    )
    assert create_resp.status_code == 201
    interview_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    assert start_resp.status_code == 200
    q1 = start_resp.json()["data"]["current_question"]

    if answer_quality == "strong":
        answers = [
            "We implement a Token Bucket rate limiter using Redis Cluster and Lua scripts for atomic decrement with sub-millisecond latency SLAs.",
            "We use the Saga Orchestration pattern with Kafka message streams and a Transactional Outbox pattern to ensure eventual consistency without 2PC locks.",
            "During a critical outage, I executed blameless triage, mitigated failures with circuit breakers, and established automated post-mortem action items.",
        ]
    elif answer_quality == "medium":
        answers = [
            "I would use Redis with basic keys and increment commands to check if rate limits are exceeded for users.",
            "We can use message queues to update services and retry when there are errors in our database transactions.",
            "I fixed the production bug quickly by restarting the service and communicating with the team.",
        ]
    else:  # weak
        answers = [
            "We use some cache and if condition to block requests.",
            "Database transactions can be committed directly across servers.",
            "I told the team what happened and looked at logs.",
        ]

    # Q1
    a1 = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q1['id']}/answer",
        json={"candidate_answer": answers[0], "duration_seconds": 60},
        headers=headers,
    )
    q2 = a1.json()["data"]["next_question"]

    # Q2
    a2 = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q2['id']}/answer",
        json={"candidate_answer": answers[1], "duration_seconds": 65},
        headers=headers,
    )
    q3 = a2.json()["data"]["next_question"]

    # Q3
    a3 = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q3['id']}/answer",
        json={"candidate_answer": answers[2], "duration_seconds": 70},
        headers=headers,
    )
    assert a3.json()["data"]["interview_completed"] is True

    # Evaluate the interview to persist overall_score and evaluations
    eval_resp = await client.post(f"/api/v1/interviews/{interview_id}/evaluate", headers=headers)
    assert eval_resp.status_code == 200

    return interview_id


@pytest.mark.asyncio
async def test_empty_history_handled_gracefully(async_test_app):
    """Verify that a brand new user with 0 interviews gets clean empty states."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="empty_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # History
    h_resp = await client.get("/api/v1/interviews/history", headers=headers)
    assert h_resp.status_code == 200
    h_data = h_resp.json()["data"]
    assert h_data["items"] == []
    assert h_data["total"] == 0
    assert h_data["total_pages"] == 0

    # Summary
    s_resp = await client.get("/api/v1/interviews/analytics/summary", headers=headers)
    assert s_resp.status_code == 200
    s_data = s_resp.json()["data"]
    assert s_data["completed_interviews"] == 0
    assert s_data["improvement_status"] == TrendDirection.INSUFFICIENT_DATA.value

    # Progress
    p_resp = await client.get("/api/v1/interviews/analytics/progress", headers=headers)
    assert p_resp.status_code == 200
    p_data = p_resp.json()["data"]
    assert p_data["best_interview"] is None
    assert p_data["score_trends"] == []


@pytest.mark.asyncio
async def test_interview_history_authenticated(async_test_app):
    """Verify authenticated user can retrieve history with all required attributes."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="history_auth@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id = await complete_mock_interview(client, headers)

    resp = await client.get("/api/v1/interviews/history", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["total"] >= 1
    item = data["items"][0]
    assert item["interview_id"] == interview_id
    assert item["role"] == "Senior Distributed Systems Architect"
    assert item["status"] == "completed"
    assert item["overall_score"] is not None
    assert item["readiness_score"] is not None
    assert item["strongest_competency"] is not None
    assert item["weakest_competency"] is not None


@pytest.mark.asyncio
async def test_interview_history_pagination(async_test_app):
    """Verify page and page_size query parameters slice history items correctly."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="history_page@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Create 3 interviews
    await complete_mock_interview(client, headers)
    await complete_mock_interview(client, headers)
    await complete_mock_interview(client, headers)

    # Page 1, size 2
    r1 = await client.get("/api/v1/interviews/history?page=1&page_size=2", headers=headers)
    assert r1.status_code == 200
    d1 = r1.json()["data"]
    assert len(d1["items"]) == 2
    assert d1["page"] == 1
    assert d1["page_size"] == 2
    assert d1["total"] == 3
    assert d1["total_pages"] == 2

    # Page 2, size 2
    r2 = await client.get("/api/v1/interviews/history?page=2&page_size=2", headers=headers)
    assert r2.status_code == 200
    d2 = r2.json()["data"]
    assert len(d2["items"]) == 1
    assert d2["page"] == 2


@pytest.mark.asyncio
async def test_history_contains_only_owned_interviews(async_test_app):
    """Verify User A's history cannot be seen by User B."""
    client, _ = async_test_app
    token_a = await register_and_get_token(client, email="owner_a_hist@example.com")
    token_b = await register_and_get_token(client, email="owner_b_hist@example.com")

    # User A creates interview
    id_a = await complete_mock_interview(client, {"Authorization": f"Bearer {token_a}"})

    # User B checks history
    resp_b = await client.get("/api/v1/interviews/history", headers={"Authorization": f"Bearer {token_b}"})
    assert resp_b.status_code == 200
    data_b = resp_b.json()["data"]

    assert data_b["total"] == 0
    assert not any(item["interview_id"] == id_a for item in data_b["items"])


@pytest.mark.asyncio
async def test_performance_summary(async_test_app):
    """Verify performance summary calculates KPIs accurately across multiple sessions."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="summary_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers, answer_quality="weak")
    await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get("/api/v1/interviews/analytics/summary", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["completed_interviews"] == 2
    assert data["average_score"] > 0
    assert data["best_score"] >= data["average_score"]
    assert data["latest_score"] > 0
    assert data["score_change_from_previous"] > 0  # weak -> strong is an improvement
    assert data["strongest_competency"] is not None
    assert data["weakest_competency"] is not None
    assert len(data["practice_priority"]) > 5


@pytest.mark.asyncio
async def test_score_trend(async_test_app):
    """Verify chronological score trend points are returned in order."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="score_trend@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    id1 = await complete_mock_interview(client, headers, answer_quality="weak")
    id2 = await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get("/api/v1/interviews/analytics/score-trend", headers=headers)
    assert resp.status_code == 200
    pts = resp.json()["data"]

    assert len(pts) == 2
    assert pts[0]["interview_id"] == id1
    assert pts[1]["interview_id"] == id2
    assert 0.0 <= pts[0]["overall_score"] <= 100.0
    assert 0.0 <= pts[1]["overall_score"] <= 100.0


@pytest.mark.asyncio
async def test_competency_trends(async_test_app):
    """Verify all 6 competency dimensions and trend points are returned."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="comp_trends@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers)
    await complete_mock_interview(client, headers)

    resp = await client.get("/api/v1/interviews/analytics/competency-trends", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert len(data["dimensions"]) == 6
    assert len(data["points"]) == 2

    dim_names = {d["dimension"] for d in data["dimensions"]}
    assert "Technical Depth" in dim_names
    assert "Problem Solving" in dim_names
    assert "Communication & Conciseness" in dim_names


@pytest.mark.asyncio
async def test_improvement_detection(async_test_app):
    """Verify that a rising score series is classified as IMPROVING."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="improving_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Weak then Strong
    await complete_mock_interview(client, headers, answer_quality="weak")
    await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get("/api/v1/interviews/analytics/summary", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["improvement_status"] == TrendDirection.IMPROVING.value


@pytest.mark.asyncio
async def test_regression_detection(async_test_app):
    """Verify that a falling score series is classified as DECLINING."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="declining_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Strong then Weak
    await complete_mock_interview(client, headers, answer_quality="strong")
    await complete_mock_interview(client, headers, answer_quality="weak")

    resp = await client.get("/api/v1/interviews/analytics/summary", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["improvement_status"] == TrendDirection.DECLINING.value


@pytest.mark.asyncio
async def test_insufficient_data_trend(async_test_app):
    """Verify that a single interview returns INSUFFICIENT_DATA for trend."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="single_int@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get("/api/v1/interviews/analytics/summary", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["improvement_status"] == TrendDirection.INSUFFICIENT_DATA.value


@pytest.mark.asyncio
async def test_recurring_weakness_detection(async_test_app):
    """Verify that repeated evaluation weaknesses across sessions are detected."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="weakness_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Weak answers have recurring gaps
    await complete_mock_interview(client, headers, answer_quality="weak")
    await complete_mock_interview(client, headers, answer_quality="weak")

    resp = await client.get("/api/v1/interviews/analytics/weaknesses", headers=headers)
    assert resp.status_code == 200
    weaknesses = resp.json()["data"]

    assert len(weaknesses) >= 1
    for w in weaknesses:
        assert w["frequency"] >= 1
        assert w["affected_interviews"] >= 1
        assert w["severity"] in [s.value for s in WeaknessSeverity]
        assert len(w["recommended_focus"]) > 5


@pytest.mark.asyncio
async def test_role_based_analytics(async_test_app):
    """Verify performance metrics are grouped and aggregated by target role."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="roles_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers, role="Staff Frontend Engineer")
    await complete_mock_interview(client, headers, role="Staff Frontend Engineer")
    await complete_mock_interview(client, headers, role="Engineering Manager")

    resp = await client.get("/api/v1/interviews/analytics/roles", headers=headers)
    assert resp.status_code == 200
    roles = resp.json()["data"]

    assert len(roles) == 2
    frontend = next(r for r in roles if r["role"] == "Staff Frontend Engineer")
    em = next(r for r in roles if r["role"] == "Engineering Manager")

    assert frontend["number_of_interviews"] == 2
    assert em["number_of_interviews"] == 1


@pytest.mark.asyncio
async def test_best_interview_detection(async_test_app):
    """Verify that progress analytics identifies the all-time peak score interview."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="best_int_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    id_weak = await complete_mock_interview(client, headers, answer_quality="weak")
    id_strong = await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get("/api/v1/interviews/analytics/progress", headers=headers)
    assert resp.status_code == 200
    best = resp.json()["data"]["best_interview"]

    assert best is not None
    assert best["interview_id"] == id_strong
    assert best["overall_score"] > 0


@pytest.mark.asyncio
async def test_most_improved_competency(async_test_app):
    """Verify most improved competency identifies dimension with highest positive delta."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="most_imp_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers, answer_quality="weak")
    await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get("/api/v1/interviews/analytics/progress", headers=headers)
    assert resp.status_code == 200
    most_imp = resp.json()["data"]["most_improved_competency"]

    if most_imp:
        assert most_imp["improvement_points"] > 0
        assert most_imp["number_of_interviews"] == 2


@pytest.mark.asyncio
async def test_readiness_progression(async_test_app):
    """Verify readiness progression tracks latest, average, best, and trend."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="readiness_prog@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers, answer_quality="medium")
    await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get("/api/v1/interviews/analytics/progress", headers=headers)
    assert resp.status_code == 200
    prog = resp.json()["data"]["readiness_progression"]

    assert prog["latest_readiness"] > 0
    assert prog["best_readiness"] >= prog["average_readiness"]
    assert prog["readiness_trend"] in [t.value for t in TrendDirection]


@pytest.mark.asyncio
async def test_next_best_focus(async_test_app):
    """Verify next best focus is evidence-based and contains actionable recommendations."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="next_focus@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers, answer_quality="medium")

    resp = await client.get("/api/v1/interviews/analytics/progress", headers=headers)
    assert resp.status_code == 200
    focus = resp.json()["data"]["next_best_focus"]

    assert len(focus["competency"]) > 2
    assert len(focus["reason"]) > 10
    assert len(focus["recommended_focus"]) > 10


@pytest.mark.asyncio
async def test_complete_progress_endpoint(async_test_app):
    """Verify GET /analytics/progress consolidates all sub-analytics into one unified payload."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="complete_prog@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers)

    resp = await client.get("/api/v1/interviews/analytics/progress", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert "summary" in data
    assert "score_trends" in data
    assert "competency_trends" in data
    assert "recurring_weaknesses" in data
    assert "role_analytics" in data
    assert "readiness_progression" in data
    assert "next_best_focus" in data


@pytest.mark.asyncio
async def test_non_owner_cannot_access_analytics(async_test_app):
    """Verify User B cannot see User A's performance analytics."""
    client, _ = async_test_app
    token_a = await register_and_get_token(client, email="user_a_priv@example.com")
    token_b = await register_and_get_token(client, email="user_b_priv@example.com")

    # User A does 2 interviews
    await complete_mock_interview(client, {"Authorization": f"Bearer {token_a}"})
    await complete_mock_interview(client, {"Authorization": f"Bearer {token_a}"})

    # User B has 0 interviews
    resp_b = await client.get("/api/v1/interviews/analytics/summary", headers={"Authorization": f"Bearer {token_b}"})
    assert resp_b.status_code == 200
    assert resp_b.json()["data"]["completed_interviews"] == 0


@pytest.mark.asyncio
async def test_unauthenticated_analytics_rejected(async_test_app):
    """Verify that unauthenticated requests to analytics routes are rejected with 401."""
    client, _ = async_test_app

    routes = [
        "/api/v1/interviews/history",
        "/api/v1/interviews/analytics/summary",
        "/api/v1/interviews/analytics/score-trend",
        "/api/v1/interviews/analytics/competency-trends",
        "/api/v1/interviews/analytics/roles",
        "/api/v1/interviews/analytics/weaknesses",
        "/api/v1/interviews/analytics/progress",
    ]

    for route in routes:
        resp = await client.get(route)
        assert resp.status_code == 401
