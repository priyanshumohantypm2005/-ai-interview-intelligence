import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.dependencies import get_db
from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.main import create_app
from app.services.evaluation_engine import (
    DeterministicEvaluationProvider,
    LLMEvaluationProvider,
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


async def register_and_get_token(client: AsyncClient, email: str = "eval_candidate@example.com") -> str:
    """Helper to register and obtain a valid candidate JWT bearer token."""
    reg_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "full_name": "Evaluation Candidate",
            "target_role": "Senior Distributed Systems Architect",
        },
    )
    assert reg_resp.status_code == 201
    return reg_resp.json()["data"]["access_token"]



async def complete_interview_flow(client: AsyncClient, headers: dict[str, str], answers: list[str] | None = None) -> tuple[str, list[str]]:
    """Helper to create, start, and complete a 3-question mock interview session."""
    default_answers = [
        "I would design a distributed Token Bucket rate limiter using Redis Cluster with Lua scripts to guarantee sub-millisecond atomic decrement operations and sliding window fallback.",
        "We implement the Saga Orchestration pattern with Kafka message queues and a Transactional Outbox pattern to guarantee eventual consistency without distributed 2PC locks.",
        "During a critical production outage, I conducted blameless triage, mitigated cascading failures with circuit breakers, and established automated post-mortem action items.",
    ]
    ans_list = answers or default_answers

    create_resp = await client.post(
        "/api/v1/interviews",
        json={
            "title": "Senior Distributed Systems Architect",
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

    q_ids = [q1["id"]]

    # Submit Answer 1
    ans_1 = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q1['id']}/answer",
        json={"candidate_answer": ans_list[0], "duration_seconds": 65},
        headers=headers,
    )
    assert ans_1.status_code == 200
    q2 = ans_1.json()["data"]["next_question"]
    q_ids.append(q2["id"])

    # Submit Answer 2
    ans_2 = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q2['id']}/answer",
        json={"candidate_answer": ans_list[1], "duration_seconds": 70},
        headers=headers,
    )
    assert ans_2.status_code == 200
    q3 = ans_2.json()["data"]["next_question"]
    q_ids.append(q3["id"])

    # Submit Answer 3 (Final)
    ans_3 = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q3['id']}/answer",
        json={"candidate_answer": ans_list[2], "duration_seconds": 80},
        headers=headers,
    )
    assert ans_3.status_code == 200
    assert ans_3.json()["data"]["interview_completed"] is True

    return interview_id, q_ids


@pytest.mark.asyncio
async def test_evaluate_completed_interview_success(async_test_app):
    """Verify that a completed interview is evaluated and returns a full diagnostic report."""
    client, session_maker = async_test_app
    token = await register_and_get_token(client, email="eval_success@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    # Trigger Evaluation
    eval_resp = await client.post(f"/api/v1/interviews/{interview_id}/evaluate", headers=headers)
    assert eval_resp.status_code == 200
    data = eval_resp.json()["data"]

    assert data["interview_id"] == interview_id
    assert 0.0 <= data["overall_score"] <= 100.0
    assert "competency_scores" in data
    assert len(data["question_evaluations"]) == 3
    assert len(data["strengths"]) > 0
    assert len(data["improvements"]) > 0

    # Verify Interview.overall_score updated in PostgreSQL
    async with session_maker() as db:
        res = await db.execute(select(Interview).where(Interview.id == interview_id))
        interview = res.scalar_one()
        assert interview.overall_score is not None
        assert interview.overall_score == data["overall_score"]


@pytest.mark.asyncio
async def test_evaluate_uncompleted_interview_fails(async_test_app):
    """Verify that attempting to evaluate an incomplete interview returns 400 Bad Request."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="uncompleted_eval@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Backend Architect", "interview_mode": "text", "difficulty_level": "medium"},
        headers=headers,
    )
    interview_id = create_resp.json()["data"]["id"]

    eval_resp = await client.post(f"/api/v1/interviews/{interview_id}/evaluate", headers=headers)
    assert eval_resp.status_code == 400
    assert "must be COMPLETED" in eval_resp.json()["error"]["message"]


@pytest.mark.asyncio
async def test_six_dimension_competency_scores_calculated(async_test_app):
    """Verify that all six platform competency dimensions are computed within bounds."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="six_dims@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    eval_resp = await client.post(f"/api/v1/interviews/{interview_id}/evaluate", headers=headers)
    assert eval_resp.status_code == 200
    comps = eval_resp.json()["data"]["competency_scores"]

    assert 0.0 <= comps["technical_depth"] <= 100.0
    assert 0.0 <= comps["problem_solving"] <= 100.0
    assert 0.0 <= comps["confidence_presence"] <= 100.0
    assert 0.0 <= comps["clarity_structure"] <= 100.0
    assert 0.0 <= comps["behavioral_leadership"] <= 100.0
    assert 0.0 <= comps["communication_conciseness"] <= 100.0


@pytest.mark.asyncio
async def test_rubric_based_evaluation_strengths_and_weaknesses(async_test_app):
    """Verify rubric-based evaluations produce structured strengths, weaknesses, and missing points."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="rubric_eval@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    eval_resp = await client.post(f"/api/v1/interviews/{interview_id}/evaluate", headers=headers)
    assert eval_resp.status_code == 200
    q_evals = eval_resp.json()["data"]["question_evaluations"]

    for qe in q_evals:
        assert isinstance(qe["strengths"], list)
        assert isinstance(qe["weaknesses"], list)
        assert isinstance(qe["missing_points"], list)
        assert len(qe["model_answer"]) > 10
        assert len(qe["feedback_summary"]) > 10


@pytest.mark.asyncio
async def test_weak_answer_vs_strong_answer_score_differentiation(async_test_app):
    """Verify that an in-depth answer scores materially higher than a generic weak answer."""
    client, _ = async_test_app
    token_weak = await register_and_get_token(client, email="weak_cand@example.com")
    token_strong = await register_and_get_token(client, email="strong_cand@example.com")

    # Weak answers
    weak_id, _ = await complete_interview_flow(
        client,
        {"Authorization": f"Bearer {token_weak}"},
        answers=["Yes I know this.", "Use a database.", "Fix the bug."],
    )
    # Strong answers
    strong_id, _ = await complete_interview_flow(
        client,
        {"Authorization": f"Bearer {token_strong}"},
        answers=[
            "I design a multi-tenant Token Bucket rate limiter in Redis Cluster using Lua scripts for sub-millisecond atomic decrement operations and sliding window buffers to prevent memory spikes.",
            "We implement the Saga Orchestration pattern combined with a Transactional Outbox pattern with Kafka and Debezium to ensure atomic message delivery and idempotency without 2PC.",
            "In our production outage post-mortem, I isolated the cascading failure using circuit breakers, restored traffic with rate limiting, and drove blameless RCA and SLO alerts.",
        ],
    )

    weak_eval = await client.post(f"/api/v1/interviews/{weak_id}/evaluate", headers={"Authorization": f"Bearer {token_weak}"})
    strong_eval = await client.post(f"/api/v1/interviews/{strong_id}/evaluate", headers={"Authorization": f"Bearer {token_strong}"})

    weak_score = weak_eval.json()["data"]["overall_score"]
    strong_score = strong_eval.json()["data"]["overall_score"]

    assert strong_score > weak_score + 15.0


@pytest.mark.asyncio
async def test_get_interview_report_endpoint(async_test_app):
    """Verify GET /api/v1/interviews/{id}/report returns diagnostic report."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="report_endpoint@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    # Initial GET /report triggers evaluation on completed interview
    rep_resp = await client.get(f"/api/v1/interviews/{interview_id}/report", headers=headers)
    assert rep_resp.status_code == 200
    assert rep_resp.json()["data"]["interview_id"] == interview_id


@pytest.mark.asyncio
async def test_get_interview_evaluations_endpoint(async_test_app):
    """Verify GET /api/v1/interviews/{id}/evaluations returns raw per-question evaluation records."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="raw_evals@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)
    await client.post(f"/api/v1/interviews/{interview_id}/evaluate", headers=headers)

    evals_resp = await client.get(f"/api/v1/interviews/{interview_id}/evaluations", headers=headers)
    assert evals_resp.status_code == 200
    evals = evals_resp.json()["data"]
    assert len(evals) == 3
    assert "depth_score" in evals[0]


@pytest.mark.asyncio
async def test_evaluation_idempotency_no_duplicate_evaluations(async_test_app):
    """Verify calling /evaluate multiple times returns cached report and never creates duplicate DB rows."""
    client, session_maker = async_test_app
    token = await register_and_get_token(client, email="idempotent_eval@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id, _ = await complete_interview_flow(client, headers)

    # Call 1
    resp_1 = await client.post(f"/api/v1/interviews/{interview_id}/evaluate", headers=headers)
    assert resp_1.status_code == 200
    score_1 = resp_1.json()["data"]["overall_score"]

    # Call 2
    resp_2 = await client.post(f"/api/v1/interviews/{interview_id}/evaluate", headers=headers)
    assert resp_2.status_code == 200
    score_2 = resp_2.json()["data"]["overall_score"]

    assert score_1 == score_2

    # Verify exactly 3 evaluation rows in DB (1 per question)
    async with session_maker() as db:
        res = await db.execute(select(Evaluation).where(Evaluation.interview_id == interview_id))
        rows = res.scalars().all()
        assert len(rows) == 3


@pytest.mark.asyncio
async def test_non_owner_cannot_evaluate_or_view_report(async_test_app):
    """Verify User B cannot evaluate or access User A's interview report."""
    client, _ = async_test_app
    token_a = await register_and_get_token(client, email="owner_a@example.com")
    token_b = await register_and_get_token(client, email="user_b@example.com")

    interview_id, _ = await complete_interview_flow(client, {"Authorization": f"Bearer {token_a}"})

    # User B attempts to evaluate User A's session -> 404
    resp_eval = await client.post(
        f"/api/v1/interviews/{interview_id}/evaluate",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert resp_eval.status_code == 404

    # User B attempts to view User A's report -> 404
    resp_rep = await client.get(
        f"/api/v1/interviews/{interview_id}/report",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert resp_rep.status_code == 404


@pytest.mark.asyncio
async def test_unauthenticated_request_rejected(async_test_app):
    """Verify unauthenticated requests to evaluation endpoints return 401 Unauthorized."""
    client, _ = async_test_app
    fake_id = "00000000-0000-0000-0000-000000000000"

    r1 = await client.post(f"/api/v1/interviews/{fake_id}/evaluate")
    assert r1.status_code == 401

    r2 = await client.get(f"/api/v1/interviews/{fake_id}/report")
    assert r2.status_code == 401


@pytest.mark.asyncio
async def test_deterministic_evaluation_fallback_on_llm_failure():
    """Verify LLMEvaluationProvider falls back to DeterministicEvaluationProvider with no API key."""
    provider = LLMEvaluationProvider()
    assert isinstance(provider.fallback, DeterministicEvaluationProvider)
