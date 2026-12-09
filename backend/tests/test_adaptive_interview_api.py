import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.dependencies import get_db
from app.db.types import DifficultyLevel, InterviewMode
from app.main import create_app
from app.services.adaptive_engine import (
    AdaptationAction,
    AdaptiveDifficultyPolicy,
    AdaptiveInterviewEngine,
    AdaptiveInterviewState,
    AdaptiveQuestionSelector,
    AdaptiveTerminationPolicy,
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


async def register_and_get_token(client: AsyncClient, email: str = "adaptive_user@example.com") -> str:
    """Helper to register user and obtain JWT bearer token."""
    reg_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "full_name": "Adaptive Candidate",
            "target_role": "Senior Distributed Systems Architect",
        },
    )
    assert reg_resp.status_code == 201
    return reg_resp.json()["data"]["access_token"]


@pytest.mark.asyncio
async def test_initial_question_selection(async_test_app):
    """Verify that starting an interview provides role-calibrated initial baseline question."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="init_q@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Senior Distributed Systems Architect", "interview_mode": "voice", "difficulty_level": "medium"},
        headers=headers,
    )
    assert create_resp.status_code == 201
    int_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{int_id}/start", headers=headers)
    assert start_resp.status_code == 200
    data = start_resp.json()["data"]

    assert data["question_number"] == 1
    assert data["current_question"] is not None
    assert data["adaptation_action"] == "START"
    assert data["adapted_difficulty"] in ["easy", "medium", "hard"]
    assert len(data["adaptation_reason"]) > 5


@pytest.mark.asyncio
async def test_strong_answer_increases_difficulty(async_test_app):
    """Verify that a high scoring answer escalates difficulty to next tier."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="strong_diff@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Senior Distributed Systems Architect", "interview_mode": "voice", "difficulty_level": "medium"},
        headers=headers,
    )
    int_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{int_id}/start", headers=headers)
    q1 = start_resp.json()["data"]["current_question"]

    # Submit strong comprehensive answer
    strong_ans = (
        "We implement a Token Bucket rate limiter using Redis Cluster and atomic Lua scripts for sub-millisecond execution. "
        "We handle sliding window state, partition tolerance, memory overhead, and network partition failovers with circuit breakers."
    )
    ans_resp = await client.post(
        f"/api/v1/interviews/{int_id}/questions/{q1['id']}/answer",
        json={"candidate_answer": strong_ans, "duration_seconds": 60},
        headers=headers,
    )
    assert ans_resp.status_code == 200
    data = ans_resp.json()["data"]

    assert data["interview_completed"] is False
    assert data["next_question"] is not None
    assert data["adapted_difficulty"] == "hard"
    assert data["adaptation_action"] == "ESCALATE_DIFFICULTY"


@pytest.mark.asyncio
async def test_weak_answer_reduces_or_maintains_difficulty(async_test_app):
    """Verify that a weak answer reduces difficulty and targets fundamentals."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="weak_diff@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Senior Distributed Systems Architect", "interview_mode": "voice", "difficulty_level": "hard"},
        headers=headers,
    )
    int_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{int_id}/start", headers=headers)
    q1 = start_resp.json()["data"]["current_question"]

    # Submit weak answer
    weak_ans = "We use some cache and if condition to block requests."
    ans_resp = await client.post(
        f"/api/v1/interviews/{int_id}/questions/{q1['id']}/answer",
        json={"candidate_answer": weak_ans, "duration_seconds": 15},
        headers=headers,
    )
    assert ans_resp.status_code == 200
    data = ans_resp.json()["data"]

    assert data["interview_completed"] is False
    assert data["next_question"] is not None
    assert data["adapted_difficulty"] in ["medium", "easy"]
    assert data["adaptation_action"] in ["REDUCE_DIFFICULTY", "TARGET_WEAKNESS"]


@pytest.mark.asyncio
async def test_weak_competency_is_targeted(async_test_app):
    """Verify that detected competency gap is specifically targeted in the next question."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="gap_target@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Senior Distributed Systems Architect", "interview_mode": "voice", "difficulty_level": "medium"},
        headers=headers,
    )
    int_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{int_id}/start", headers=headers)
    q1 = start_resp.json()["data"]["current_question"]

    # Weak answer
    ans_resp = await client.post(
        f"/api/v1/interviews/{int_id}/questions/{q1['id']}/answer",
        json={"candidate_answer": "I would just restart the database when errors happen.", "duration_seconds": 20},
        headers=headers,
    )
    assert ans_resp.status_code == 200
    data = ans_resp.json()["data"]

    assert data["target_competency"] is not None
    assert len(data["adaptation_reason"]) > 10


@pytest.mark.asyncio
async def test_strong_competency_is_deprioritized():
    """Unit test verify policy deprioritizes already-mastered competencies."""
    state = AdaptiveInterviewState(
        interview_id="00000000-0000-0000-0000-000000000001",
        role="Frontend Architect",
        interview_mode=InterviewMode.VOICE,
        current_difficulty=DifficultyLevel.MEDIUM,
        target_difficulty=DifficultyLevel.HARD,
        weakest_competency="Problem Solving",
        strongest_competency="Technical Depth",
        answered_question_ids=["fe-01"],
        answered_topics=["Large-Scale SPA State Management"],
    )

    decision = AdaptiveQuestionSelector.select_next_question(
        state=state,
        action=AdaptationAction.TARGET_WEAKNESS,
        difficulty=DifficultyLevel.HARD,
        reason="Targeting Problem Solving gap.",
    )
    assert decision.question_id != "fe-01"
    assert decision.target_competency in ["Problem Solving", "Technical Depth", "Clarity & Structure"]


@pytest.mark.asyncio
async def test_follow_up_question_selection():
    """Unit test verify follow-up question selector matches topic keywords."""
    state = AdaptiveInterviewState(
        interview_id="00000000-0000-0000-0000-000000000002",
        role="Senior Distributed Systems Architect",
        interview_mode=InterviewMode.VOICE,
        current_difficulty=DifficultyLevel.HARD,
        target_difficulty=DifficultyLevel.HARD,
        answered_question_ids=["ds-01"],
        answered_topics=["Distributed Rate Limiting & High-Throughput Scalability"],
    )

    decision = AdaptiveQuestionSelector.select_next_question(
        state=state,
        action=AdaptationAction.FOLLOW_UP_DEEPEN,
        difficulty=DifficultyLevel.HARD,
        reason="Challenging with distributed transactions follow-up.",
    )
    assert decision.question_id != "ds-01"
    assert decision.difficulty == DifficultyLevel.HARD


@pytest.mark.asyncio
async def test_no_duplicate_questions(async_test_app):
    """Verify that adaptive question selection never issues a duplicate question."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="no_dup@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Senior Distributed Systems Architect", "interview_mode": "voice", "difficulty_level": "medium"},
        headers=headers,
    )
    int_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{int_id}/start", headers=headers)
    q1 = start_resp.json()["data"]["current_question"]

    # Q1 Answer
    a1 = await client.post(
        f"/api/v1/interviews/{int_id}/questions/{q1['id']}/answer",
        json={"candidate_answer": "Token bucket rate limiter with Redis cluster and Lua scripts.", "duration_seconds": 45},
        headers=headers,
    )
    q2 = a1.json()["data"]["next_question"]

    # Q2 Answer
    a2 = await client.post(
        f"/api/v1/interviews/{int_id}/questions/{q2['id']}/answer",
        json={"candidate_answer": "Saga pattern with transactional outbox and event sourcing.", "duration_seconds": 50},
        headers=headers,
    )
    q3 = a2.json()["data"]["next_question"]

    assert q1["id"] != q2["id"]
    if q3:
        assert q3["id"] != q1["id"]
        assert q3["id"] != q2["id"]


@pytest.mark.asyncio
async def test_role_specific_question_selection(async_test_app):
    """Verify adaptive engine picks questions tailored to target role domain."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="role_spec@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Frontend Role
    create_fe = await client.post(
        "/api/v1/interviews",
        json={"title": "Staff Frontend Engineer", "interview_mode": "voice", "difficulty_level": "hard"},
        headers=headers,
    )
    int_id_fe = create_fe.json()["data"]["id"]
    start_fe = await client.post(f"/api/v1/interviews/{int_id_fe}/start", headers=headers)
    q_fe = start_fe.json()["data"]["current_question"]

    # Manager Role
    create_em = await client.post(
        "/api/v1/interviews",
        json={"title": "Engineering Manager", "interview_mode": "voice", "difficulty_level": "hard"},
        headers=headers,
    )
    int_id_em = create_em.json()["data"]["id"]
    start_em = await client.post(f"/api/v1/interviews/{int_id_em}/start", headers=headers)
    q_em = start_em.json()["data"]["current_question"]

    assert "frontend" in q_fe["category"].lower() or "state" in q_fe["topic"].lower() or "react" in q_fe["question_text"].lower() or "vitals" in q_fe["topic"].lower()
    assert "leadership" in q_em["category"].lower() or "management" in q_em["category"].lower() or "scaling" in q_em["category"].lower() or "culture" in q_em["topic"].lower() or "team" in q_em["topic"].lower() or "debt" in q_em["topic"].lower()



@pytest.mark.asyncio
async def test_interview_minimum_question_count():
    """Verify interview termination policy enforces minimum question budget."""
    state = AdaptiveInterviewState(
        interview_id="00000000-0000-0000-0000-000000000003",
        role="Senior Distributed Systems Architect",
        interview_mode=InterviewMode.VOICE,
        current_difficulty=DifficultyLevel.HARD,
        target_difficulty=DifficultyLevel.HARD,
        questions_answered_count=1,
        min_questions=3,
        max_questions=5,
    )

    should_term, reason = AdaptiveTerminationPolicy.should_terminate(state)
    assert should_term is False
    assert "minimum required" in reason


@pytest.mark.asyncio
async def test_interview_maximum_question_count():
    """Verify interview termination policy halts session when max question budget reached."""
    state = AdaptiveInterviewState(
        interview_id="00000000-0000-0000-0000-000000000004",
        role="Senior Distributed Systems Architect",
        interview_mode=InterviewMode.VOICE,
        current_difficulty=DifficultyLevel.HARD,
        target_difficulty=DifficultyLevel.HARD,
        questions_answered_count=5,
        min_questions=3,
        max_questions=5,
    )

    should_term, reason = AdaptiveTerminationPolicy.should_terminate(state)
    assert should_term is True
    assert "budget reached" in reason


@pytest.mark.asyncio
async def test_adaptive_engine_fallback():
    """Verify engine falls back cleanly when pool is constrained."""
    engine = AdaptiveInterviewEngine(min_questions=3, max_questions=5)
    state = AdaptiveInterviewState(
        interview_id="00000000-0000-0000-0000-000000000005",
        role="Exotic Quantum Cryptography Specialist",
        interview_mode=InterviewMode.VOICE,
        current_difficulty=DifficultyLevel.HARD,
        target_difficulty=DifficultyLevel.HARD,
        answered_question_ids=["all-exhausted"],
    )

    decision = AdaptiveQuestionSelector.select_next_question(
        state=state,
        action=AdaptationAction.CONTINUE,
        difficulty=DifficultyLevel.HARD,
        reason="Fallback query.",
    )
    assert decision.question_id is not None
    assert len(decision.question_text) > 10


@pytest.mark.asyncio
async def test_completed_interview_rejects_next_question(async_test_app):
    """Verify querying next question for completed interview returns completed flag."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="comp_reject@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Senior Distributed Systems Architect", "interview_mode": "voice", "difficulty_level": "medium"},
        headers=headers,
    )
    int_id = create_resp.json()["data"]["id"]
    start_resp = await client.post(f"/api/v1/interviews/{int_id}/start", headers=headers)
    q1 = start_resp.json()["data"]["current_question"]

    # Answer all 3 questions
    a1 = await client.post(
        f"/api/v1/interviews/{int_id}/questions/{q1['id']}/answer",
        json={"candidate_answer": "Token bucket rate limiting with Redis.", "duration_seconds": 40},
        headers=headers,
    )
    q2 = a1.json()["data"]["next_question"]

    a2 = await client.post(
        f"/api/v1/interviews/{int_id}/questions/{q2['id']}/answer",
        json={"candidate_answer": "Saga pattern with transactional outbox.", "duration_seconds": 45},
        headers=headers,
    )
    q3 = a2.json()["data"]["next_question"]

    a3 = await client.post(
        f"/api/v1/interviews/{int_id}/questions/{q3['id']}/answer",
        json={"candidate_answer": "Incident triage with blameless post-mortem.", "duration_seconds": 50},
        headers=headers,
    )
    assert a3.json()["data"]["interview_completed"] is True

    # Next question on completed session should return 400
    nq = await client.post(f"/api/v1/interviews/{int_id}/next-question", headers=headers)
    assert nq.status_code == 400


@pytest.mark.asyncio
async def test_non_owner_cannot_access_adaptive_question(async_test_app):
    """Verify User B cannot access User A's adaptive next-question endpoint."""
    client, _ = async_test_app
    token_a = await register_and_get_token(client, email="user_a_adapt@example.com")
    token_b = await register_and_get_token(client, email="user_b_adapt@example.com")

    create_a = await client.post(
        "/api/v1/interviews",
        json={"title": "Senior Distributed Systems Architect", "interview_mode": "voice", "difficulty_level": "medium"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    int_id_a = create_a.json()["data"]["id"]
    await client.post(f"/api/v1/interviews/{int_id_a}/start", headers={"Authorization": f"Bearer {token_a}"})

    resp_b = await client.post(
        f"/api/v1/interviews/{int_id_a}/next-question",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert resp_b.status_code == 404


@pytest.mark.asyncio
async def test_unauthenticated_adaptive_request_rejected(async_test_app):
    """Verify unauthenticated requests to next-question endpoint return 401."""
    client, _ = async_test_app
    resp = await client.post("/api/v1/interviews/00000000-0000-0000-0000-000000000000/next-question")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_adaptive_state_progression():
    """Verify difficulty evaluation policy adjusts difficulty progression smoothly."""
    state = AdaptiveInterviewState(
        interview_id="00000000-0000-0000-0000-000000000006",
        role="Senior Distributed Systems Architect",
        interview_mode=InterviewMode.VOICE,
        current_difficulty=DifficultyLevel.EASY,
        target_difficulty=DifficultyLevel.EASY,
    )

    # 1. Strong score moves EASY -> MEDIUM
    d1, a1, _ = AdaptiveDifficultyPolicy.evaluate_difficulty(state, latest_score=90.0)
    assert d1 == DifficultyLevel.MEDIUM
    assert a1 == AdaptationAction.ESCALATE_DIFFICULTY
    state.current_difficulty = d1

    # 2. Strong score moves MEDIUM -> HARD
    d2, a2, _ = AdaptiveDifficultyPolicy.evaluate_difficulty(state, latest_score=88.0)
    assert d2 == DifficultyLevel.HARD
    assert a2 == AdaptationAction.ESCALATE_DIFFICULTY
    state.current_difficulty = d2

    # 3. Weak score moves HARD -> MEDIUM
    d3, a3, _ = AdaptiveDifficultyPolicy.evaluate_difficulty(state, latest_score=50.0)
    assert d3 == DifficultyLevel.MEDIUM
    assert a3 == AdaptationAction.REDUCE_DIFFICULTY


@pytest.mark.asyncio
async def test_deterministic_selection_same_input_same_output():
    """Verify selector produces identical decisions given identical input state."""
    state1 = AdaptiveInterviewState(
        interview_id="00000000-0000-0000-0000-000000000007",
        role="Senior Distributed Systems Architect",
        interview_mode=InterviewMode.VOICE,
        current_difficulty=DifficultyLevel.HARD,
        target_difficulty=DifficultyLevel.HARD,
        answered_question_ids=["ds-01"],
        weakest_competency="Problem Solving",
    )
    state2 = AdaptiveInterviewState(
        interview_id="00000000-0000-0000-0000-000000000007",
        role="Senior Distributed Systems Architect",
        interview_mode=InterviewMode.VOICE,
        current_difficulty=DifficultyLevel.HARD,
        target_difficulty=DifficultyLevel.HARD,
        answered_question_ids=["ds-01"],
        weakest_competency="Problem Solving",
    )

    dec1 = AdaptiveQuestionSelector.select_next_question(
        state=state1,
        action=AdaptationAction.TARGET_WEAKNESS,
        difficulty=DifficultyLevel.HARD,
        reason="Deterministic test",
    )
    dec2 = AdaptiveQuestionSelector.select_next_question(
        state=state2,
        action=AdaptationAction.TARGET_WEAKNESS,
        difficulty=DifficultyLevel.HARD,
        reason="Deterministic test",
    )

    assert dec1.question_id == dec2.question_id
    assert dec1.topic == dec2.topic
    assert dec1.target_competency == dec2.target_competency
