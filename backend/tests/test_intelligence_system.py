import uuid
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.dependencies import get_db
from app.db.models.resume import Resume
from app.db.types import DifficultyLevel
from app.main import create_app
from app.schemas.analytics import TrendDirection
from app.schemas.intelligence import CalibrationState, CompetencyPriorityLevel
from app.services.adaptive_engine.models import AdaptationAction, AdaptiveInterviewState
from app.services.adaptive_engine.policy import AdaptiveDifficultyPolicy
from app.services.adaptive_engine.selector import AdaptiveQuestionSelector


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


async def register_and_get_token(client: AsyncClient, email: str = "intel_user@example.com") -> str:
    """Helper to register user and obtain JWT bearer token."""
    reg_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "full_name": "Intelligence Candidate",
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
    """Helper to create, answer, and evaluate an interview session."""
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

    # Evaluate
    eval_resp = await client.post(f"/api/v1/interviews/{interview_id}/evaluate", headers=headers)
    assert eval_resp.status_code == 200

    return interview_id


@pytest.mark.asyncio
async def test_zero_interviews_candidate_profile(async_test_app):
    """Verify truthful calibration state NO_DATA when candidate has 0 completed interviews."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="zero_intel@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    resp = await client.get("/api/v1/interviews/intelligence/profile", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["calibration_state"] == CalibrationState.NO_DATA.value
    assert "Complete your first interview to establish your baseline" in data["calibration_message"]
    assert data["performance_profile"]["completed_interviews"] == 0
    assert data["performance_profile"]["baseline_score"] is None
    assert data["performance_profile"]["latest_score"] is None
    assert data["performance_profile"]["score_trend"] == TrendDirection.INSUFFICIENT_DATA.value
    assert data["longitudinal_insights"] is None


@pytest.mark.asyncio
async def test_one_interview_baseline_profile(async_test_app):
    """Verify calibration state BASELINE with 1 completed interview and no longitudinal claims."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="one_intel@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get("/api/v1/interviews/intelligence/profile", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["calibration_state"] == CalibrationState.BASELINE.value
    assert "Your first interview establishes your baseline" in data["calibration_message"]
    assert data["performance_profile"]["completed_interviews"] == 1
    assert data["performance_profile"]["baseline_score"] is not None
    assert data["performance_profile"]["latest_score"] == data["performance_profile"]["baseline_score"]
    assert data["performance_profile"]["score_trend"] == TrendDirection.INSUFFICIENT_DATA.value
    assert data["longitudinal_insights"] is None


@pytest.mark.asyncio
async def test_two_interviews_calibrating_profile(async_test_app):
    """Verify calibration state CALIBRATING with 2 completed interviews allowing direct comparison."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="two_intel@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers, answer_quality="medium")
    await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get("/api/v1/interviews/intelligence/profile", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["calibration_state"] == CalibrationState.CALIBRATING.value
    assert "Your latest interview can now be compared with your baseline" in data["calibration_message"]
    assert data["performance_profile"]["completed_interviews"] == 2
    assert data["performance_profile"]["score_delta"] is not None
    assert data["performance_profile"]["score_delta"] >= 0  # medium -> strong improved
    assert data["longitudinal_insights"] is None


@pytest.mark.asyncio
async def test_three_plus_interviews_longitudinal_insights(async_test_app):
    """Verify calibration state CALIBRATED with 3+ interviews revealing longitudinal insights."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="three_intel@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    await complete_mock_interview(client, headers, answer_quality="weak")
    await complete_mock_interview(client, headers, answer_quality="medium")
    await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get("/api/v1/interviews/intelligence/profile", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["calibration_state"] == CalibrationState.CALIBRATED.value
    assert "longitudinal insights" in data["calibration_message"]
    assert data["performance_profile"]["completed_interviews"] == 3
    assert data["performance_profile"]["score_trend"] == TrendDirection.IMPROVING.value

    # Longitudinal insights populated
    longitudinal = data["longitudinal_insights"]
    assert longitudinal is not None
    assert "consistency_rating" in longitudinal
    assert len(longitudinal["key_patterns"]) > 0


@pytest.mark.asyncio
async def test_personalized_interview_plan_endpoint(async_test_app):
    """Verify /intelligence/plan returns tailored strategy targeting candidate gaps."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="plan_intel@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # First complete an interview
    await complete_mock_interview(client, headers, answer_quality="medium")

    resp = await client.get(
        "/api/v1/interviews/intelligence/plan?role=Senior Distributed Systems Architect&difficulty=medium",
        headers=headers,
    )
    assert resp.status_code == 200
    data = resp.json()["data"]

    assert data["role"] == "Senior Distributed Systems Architect"
    assert "candidate_rationale" in data
    assert len(data["candidate_rationale"]) > 10
    assert data["planned_question_count"] == 4
    assert data["primary_focus_competency"] is not None


@pytest.mark.asyncio
async def test_ai_coach_context_aware_chat(async_test_app):
    """Verify AI coach replies adapt truthfully to 0 vs 1 vs 3 sessions."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="coach_chat_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Chat with 0 interviews
    resp0 = await client.post(
        "/api/v1/interviews/intelligence/coach/chat",
        json={"message": "What should I practice today?"},
        headers=headers,
    )
    assert resp0.status_code == 200
    d0 = resp0.json()["data"]
    assert "haven't completed a mock interview" in d0["reply"]
    assert "Complete your first interview" in d0["calibration_note"]

    # 2. Complete 1 interview and chat
    await complete_mock_interview(client, headers, answer_quality="strong")
    resp1 = await client.post(
        "/api/v1/interviews/intelligence/coach/chat",
        json={"message": "Am I improving?"},
        headers=headers,
    )
    assert resp1.status_code == 200
    d1 = resp1.json()["data"]
    assert "1 interview session" in d1["reply"]
    assert "More interview data is needed to establish a reliable trend" in d1["reply"]

    # 3. Ask about weakest competency
    resp_weak = await client.post(
        "/api/v1/interviews/intelligence/coach/chat",
        json={"message": "How do I improve my weakest competency?"},
        headers=headers,
    )
    assert resp_weak.status_code == 200
    assert "biggest opportunity" in resp_weak.json()["data"]["reply"]


@pytest.mark.asyncio
async def test_cross_user_isolation(async_test_app):
    """Verify User A cannot access User B's intelligence profile or leak data."""
    client, _ = async_test_app
    token_a = await register_and_get_token(client, email="user_a@example.com")
    token_b = await register_and_get_token(client, email="user_b@example.com")

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # User A completes 2 interviews
    await complete_mock_interview(client, headers_a, answer_quality="strong")
    await complete_mock_interview(client, headers_a, answer_quality="strong")

    # User B has 0 interviews
    resp_b = await client.get("/api/v1/interviews/intelligence/profile", headers=headers_b)
    assert resp_b.status_code == 200
    data_b = resp_b.json()["data"]
    assert data_b["calibration_state"] == CalibrationState.NO_DATA.value
    assert data_b["performance_profile"]["completed_interviews"] == 0

    # User A has 2 interviews
    resp_a = await client.get("/api/v1/interviews/intelligence/profile", headers=headers_a)
    assert resp_a.status_code == 200
    data_a = resp_a.json()["data"]
    assert data_a["calibration_state"] == CalibrationState.CALIBRATING.value
    assert data_a["performance_profile"]["completed_interviews"] == 2


@pytest.mark.asyncio
async def test_diagnostic_report_competency_insights(async_test_app):
    """Verify post-interview diagnostic report includes personalized competency insights."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="diag_insights@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    interview_id = await complete_mock_interview(client, headers, answer_quality="strong")

    resp = await client.get(f"/api/v1/interviews/{interview_id}/report", headers=headers)
    assert resp.status_code == 200
    report = resp.json()["data"]

    assert "competency_insights" in report
    insights = report["competency_insights"]
    assert len(insights) == 6

    # Verify dimensional structure
    dims = [ins["dimension"] for ins in insights]
    assert "Technical Depth" in dims
    assert "Problem Solving" in dims

    for ins in insights:
        assert "evidence" in ins and len(ins["evidence"]) > 5
        assert "historical_context" in ins and len(ins["historical_context"]) > 5
        assert "what_needs_work" in ins and len(ins["what_needs_work"]) > 5
        assert "next_action" in ins and len(ins["next_action"]) > 5


@pytest.mark.asyncio
async def test_resume_vs_interview_skill_distinction(async_test_app):
    """Verify resume claimed skills are clearly distinguished from interview-verified skills."""
    client, session_factory = async_test_app
    token = await register_and_get_token(client, email="resume_candidate@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Obtain user ID from auth
    me_resp = await client.get("/api/v1/auth/me", headers=headers)
    user_id_str = me_resp.json()["data"]["id"]

    import uuid
    u_id = uuid.UUID(user_id_str)

    # Insert a resume with skills
    async with session_factory() as session:
        resume = Resume(
            user_id=u_id,
            filename="Senior_Architect_Resume.pdf",
            file_path="/uploads/resumes/resume.pdf",
            file_format="pdf",
            file_size_bytes=1024,
            raw_text="Experienced in Python, PostgreSQL, and Kubernetes.",
            parsed_data={"skills": ["Python", "PostgreSQL", "Kubernetes", "Quantum Computing"]},
            is_primary=True,
        )
        session.add(resume)
        await session.commit()

    # Before interview: skills are extracted but unverified
    resp = await client.get("/api/v1/interviews/intelligence/profile", headers=headers)
    assert resp.status_code == 200
    resume_conn = resp.json()["data"]["resume_intelligence"]
    assert resume_conn["has_resume"] is True
    assert "Quantum Computing" in resume_conn["unverified_resume_skills"]
    assert "Resume claims represent candidate background" in resume_conn["distinction_note"]


def test_anti_repetition_question_selector():
    """Verify AdaptiveQuestionSelector excludes historical answered IDs across sessions."""
    state = AdaptiveInterviewState(
        interview_id=uuid.uuid4(),
        role="Backend Engineer",
        interview_mode="voice",  # type: ignore
        current_difficulty=DifficultyLevel.MEDIUM,
        target_difficulty=DifficultyLevel.MEDIUM,
        answered_question_ids=["q1"],
    )

    # Question q2 was answered in a previous session
    decision = AdaptiveQuestionSelector.select_next_question(
        state=state,
        action=AdaptationAction.START,
        difficulty=DifficultyLevel.MEDIUM,
        reason="Test selection",
        historical_answered_ids=["q-tech-01", "q-tech-02"],
    )

    assert decision.question_id not in ["q-tech-01", "q-tech-02"]


def test_candidate_friendly_difficulty_explanation():
    """Verify AdaptiveDifficultyPolicy generates candidate-first explanations."""
    exp_esc = AdaptiveDifficultyPolicy.get_candidate_explanation(
        AdaptationAction.ESCALATE_DIFFICULTY, DifficultyLevel.HARD
    )
    assert "deeper version" in exp_esc

    exp_red = AdaptiveDifficultyPolicy.get_candidate_explanation(
        AdaptationAction.REDUCE_DIFFICULTY, DifficultyLevel.EASY
    )
    assert "reinforce core foundations" in exp_red
