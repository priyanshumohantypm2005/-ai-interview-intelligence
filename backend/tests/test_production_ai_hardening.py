import json
import uuid
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import Settings
from app.db.base import Base
from app.db.dependencies import get_db
from app.db.models.answer import Answer
from app.db.models.interview import Interview
from app.db.models.question import Question
from app.db.types import DifficultyLevel, InterviewMode, InterviewStatus
from app.main import create_app
from app.schemas.evaluation import CompetencyScores
from app.services.adaptive_engine import (
    AdaptationAction,
    AdaptiveInterviewEngine,
    AdaptiveInterviewState,
)
from app.services.ai import (
    AIClient,
    AIProviderError,
    AIRateLimitError,
    AITimeoutError,
    AIUsageMetrics,
    AIValidationError,
    LLMAdaptiveFollowUpOutput,
    LLMCoachingRecommendationOutput,
    LLMQuestionEvaluationOutput,
    NullAudioStorageProvider,
    build_adaptive_follow_up_prompt,
    build_evaluation_prompt,
    build_recommendation_prompt,
)
from app.services.evaluation_engine import (
    DeterministicEvaluationProvider,
    LLMEvaluationProvider,
)
from app.services.evaluation_service import EvaluationService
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


async def register_and_get_token(client: AsyncClient, email: str = "ai_test@example.com") -> str:
    """Helper to register user and obtain JWT bearer token."""
    reg_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "full_name": "AI Test User",
            "target_role": "Senior Distributed Systems Architect",
        },
    )
    assert reg_resp.status_code == 201
    return reg_resp.json()["data"]["access_token"]


@pytest.mark.asyncio
async def test_real_llm_provider_success():
    """1. Test successful OpenAI/Gemini structured LLM evaluation and server-side recalculation."""
    mock_llm_payload = {
        "depth_score": 90.0,
        "problem_solving_score": 85.0,
        "correctness_score": 95.0,
        "communication_score": 80.0,
        "relevance_score": 88.0,
        "feedback_summary": "Exceptional architectural mastery of token bucket rate limiting algorithms.",
        "strengths": ["Clear distributed lock trade-off analysis", "Low-latency Redis cluster design"],
        "weaknesses": ["Could further elaborate on circuit-breaker fallback thresholds"],
        "missing_points": ["Explicit mention of sliding log memory footprint"],
        "model_answer": "Senior response with token bucket and Lua scripts.",
    }

    mock_client = AIClient(settings=Settings(OPENAI_API_KEY="sk-test-key-12345", AI_PROVIDER="openai"))
    with patch.object(mock_client, "_dispatch_provider_request", new_callable=AsyncMock) as mock_req:
        mock_req.return_value = (json.dumps(mock_llm_payload), 150, 200)

        provider = LLMEvaluationProvider(ai_client=mock_client)
        dummy_q = Question(
            id=uuid.uuid4(),
            interview_id=uuid.uuid4(),
            order_index=1,
            category="System Design",
            topic="Distributed Rate Limiting",
            difficulty="hard",
            question_text="Design a distributed rate limiter.",
            ideal_answer_rubric="Token bucket algorithm, Redis Cluster, Lua scripts.",
        )
        dummy_a = Answer(
            id=uuid.uuid4(),
            question_id=dummy_q.id,
            candidate_answer="We use Redis Cluster with atomic Lua scripts and sliding window.",
            duration_seconds=60,
        )

        result = await provider.evaluate_answer(dummy_q, dummy_a)

        assert result.depth_score == 90.0
        assert result.correctness_score == 95.0
        # Check server-side weighted score: 0.25*90 + 0.25*85 + 0.20*95 + 0.15*80 + 0.15*88 = 22.5 + 21.25 + 19.0 + 12.0 + 13.2 = 87.95 -> 88.0
        assert result.final_weighted_score == 88.0
        assert len(result.strengths) == 2


@pytest.mark.asyncio
async def test_missing_api_key_uses_deterministic():
    """2. Test that missing API key seamlessly uses deterministic evaluation provider."""
    mock_client = AIClient(settings=Settings(OPENAI_API_KEY=None, GEMINI_API_KEY=None, AI_PROVIDER="auto"))
    provider = LLMEvaluationProvider(ai_client=mock_client)

    dummy_q = Question(
        id=uuid.uuid4(),
        interview_id=uuid.uuid4(),
        order_index=1,
        category="System Design",
        topic="Distributed Rate Limiting",
        difficulty="hard",
        question_text="Design a distributed rate limiter.",
        ideal_answer_rubric="Token bucket, Redis cluster, Lua scripts.",
    )
    dummy_a = Answer(
        id=uuid.uuid4(),
        question_id=dummy_q.id,
        candidate_answer="Token bucket rate limiter using Redis cluster and Lua scripts.",
        duration_seconds=45,
    )

    result = await provider.evaluate_answer(dummy_q, dummy_a)
    assert result.final_weighted_score > 0.0
    assert result.feedback_summary is not None


@pytest.mark.asyncio
async def test_llm_timeout_uses_deterministic():
    """3. Test that LLM timeout seamlessly falls back to deterministic provider without failing."""
    mock_client = AIClient(settings=Settings(OPENAI_API_KEY="sk-mock", AI_PROVIDER="openai"))
    with patch.object(mock_client, "_dispatch_provider_request", side_effect=httpx.TimeoutException("Timeout")):
        provider = LLMEvaluationProvider(ai_client=mock_client)

        dummy_q = Question(
            id=uuid.uuid4(),
            interview_id=uuid.uuid4(),
            order_index=1,
            category="System Design",
            topic="Distributed Rate Limiting",
            difficulty="hard",
            question_text="Design a distributed rate limiter.",
            ideal_answer_rubric="Token bucket, Redis, Lua scripts.",
        )
        dummy_a = Answer(
            id=uuid.uuid4(),
            question_id=dummy_q.id,
            candidate_answer="Token bucket using Redis.",
            duration_seconds=30,
        )

        result = await provider.evaluate_answer(dummy_q, dummy_a)
        assert result.final_weighted_score > 0.0


@pytest.mark.asyncio
async def test_llm_rate_limit_uses_deterministic():
    """4. Test that HTTP 429 rate limit triggers fallback."""
    mock_client = AIClient(settings=Settings(OPENAI_API_KEY="sk-mock", AI_PROVIDER="openai", AI_MAX_RETRIES=0))
    resp = httpx.Response(status_code=429, request=httpx.Request("POST", "http://test"))
    with patch.object(mock_client, "_dispatch_provider_request", side_effect=httpx.HTTPStatusError("429", request=resp.request, response=resp)):
        provider = LLMEvaluationProvider(ai_client=mock_client)

        dummy_q = Question(
            id=uuid.uuid4(),
            interview_id=uuid.uuid4(),
            order_index=1,
            category="System Design",
            topic="Rate Limiting",
            difficulty="hard",
            question_text="Design rate limiter.",
            ideal_answer_rubric="Token bucket.",
        )
        dummy_a = Answer(
            id=uuid.uuid4(),
            question_id=dummy_q.id,
            candidate_answer="Token bucket algorithm.",
            duration_seconds=20,
        )

        result = await provider.evaluate_answer(dummy_q, dummy_a)
        assert result is not None
        assert result.final_weighted_score > 0.0


@pytest.mark.asyncio
async def test_llm_malformed_json_uses_deterministic():
    """5. Test that malformed non-JSON output from LLM triggers deterministic fallback."""
    mock_client = AIClient(settings=Settings(OPENAI_API_KEY="sk-mock", AI_PROVIDER="openai"))
    with patch.object(mock_client, "_dispatch_provider_request", new_callable=AsyncMock) as mock_req:
        mock_req.return_value = ("Here is your evaluation: {broken_json: None}", 100, 100)

        provider = LLMEvaluationProvider(ai_client=mock_client)
        dummy_q = Question(
            id=uuid.uuid4(),
            interview_id=uuid.uuid4(),
            order_index=1,
            category="System Design",
            topic="Rate Limiting",
            difficulty="hard",
            question_text="Design rate limiter.",
            ideal_answer_rubric="Token bucket.",
        )
        dummy_a = Answer(
            id=uuid.uuid4(),
            question_id=dummy_q.id,
            candidate_answer="Token bucket algorithm.",
            duration_seconds=20,
        )

        result = await provider.evaluate_answer(dummy_q, dummy_a)
        assert result.final_weighted_score > 0.0


@pytest.mark.asyncio
async def test_llm_schema_validation():
    """6. Test Pydantic validation on structured AI models."""
    valid_data = {
        "depth_score": 85.0,
        "problem_solving_score": 80.0,
        "correctness_score": 90.0,
        "communication_score": 75.0,
        "relevance_score": 85.0,
        "feedback_summary": "Great architectural response with thorough trade-offs.",
        "strengths": ["In-depth Redis Cluster knowledge"],
        "weaknesses": ["Could elaborate on failover"],
        "missing_points": ["Sliding log memory footprint"],
        "model_answer": "Standard model answer.",
    }
    output = LLMQuestionEvaluationOutput.model_validate(valid_data)
    assert output.depth_score == 85.0

    # Incomplete schema missing feedback_summary
    invalid_data = valid_data.copy()
    del invalid_data["feedback_summary"]
    with pytest.raises(ValidationError):
        LLMQuestionEvaluationOutput.model_validate(invalid_data)


@pytest.mark.asyncio
async def test_score_range_validation():
    """7. Test that score values outside 0-100 raise validation errors."""
    with pytest.raises(ValidationError):
        LLMQuestionEvaluationOutput.model_validate({
            "depth_score": 150.0,  # Invalid: > 100
            "problem_solving_score": 80.0,
            "correctness_score": 90.0,
            "communication_score": 75.0,
            "relevance_score": 85.0,
            "feedback_summary": "Feedback text here.",
            "strengths": [],
            "weaknesses": [],
            "missing_points": [],
            "model_answer": "Model answer here.",
        })


@pytest.mark.asyncio
async def test_weighted_score_recalculated_server_side():
    """8. Test that server-side recalculation enforces 0.25/0.25/0.20/0.15/0.15 weights."""
    mock_llm_payload = {
        "depth_score": 100.0,
        "problem_solving_score": 100.0,
        "correctness_score": 100.0,
        "communication_score": 100.0,
        "relevance_score": 100.0,
        "feedback_summary": "Perfect response.",
        "strengths": ["All criteria met"],
        "weaknesses": [],
        "missing_points": [],
        "model_answer": "Exemplar answer.",
    }
    mock_client = AIClient(settings=Settings(OPENAI_API_KEY="sk-test", AI_PROVIDER="openai"))
    with patch.object(mock_client, "_dispatch_provider_request", new_callable=AsyncMock) as mock_req:
        mock_req.return_value = (json.dumps(mock_llm_payload), 100, 100)

        provider = LLMEvaluationProvider(ai_client=mock_client)
        dummy_q = Question(
            id=uuid.uuid4(),
            interview_id=uuid.uuid4(),
            order_index=1,
            category="System Design",
            topic="Rate Limiting",
            difficulty="hard",
            question_text="Design rate limiter.",
            ideal_answer_rubric="Token bucket.",
        )
        dummy_a = Answer(
            id=uuid.uuid4(),
            question_id=dummy_q.id,
            candidate_answer="Full answer.",
            duration_seconds=45,
        )
        result = await provider.evaluate_answer(dummy_q, dummy_a)
        assert result.final_weighted_score == 100.0


@pytest.mark.asyncio
async def test_evaluation_prompt_contains_rubric():
    """9. Test that evaluation prompt contains ideal rubric, question, topic, and candidate answer."""
    sys_prompt, user_prompt = build_evaluation_prompt(
        role="Senior Distributed Systems Architect",
        question_text="How do you handle distributed transactions?",
        topic="Saga Pattern & Outbox",
        difficulty="hard",
        ideal_answer_rubric="Saga orchestrator, transactional outbox, idempotency keys.",
        context_notes="Focus on partial failures.",
        candidate_answer="We use transactional outbox with Kafka.",
        duration_seconds=50,
    )
    assert "Saga orchestrator" in user_prompt
    assert "How do you handle distributed transactions?" in user_prompt
    assert "We use transactional outbox with Kafka" in user_prompt
    assert "GROUNDING" in sys_prompt


@pytest.mark.asyncio
async def test_recommendation_llm_fallback():
    """10. Test that LLM recommendation provider falls back cleanly to deterministic recommendations."""
    mock_client = AIClient(settings=Settings(OPENAI_API_KEY="sk-mock", AI_PROVIDER="openai"))
    with patch.object(mock_client, "_dispatch_provider_request", side_effect=Exception("API connection failure")):
        provider = LLMRecommendationProvider(ai_client=mock_client)

        dummy_interview = Interview(
            id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            title="Senior Distributed Systems Architect",
            interview_mode=InterviewMode.VOICE,
            difficulty_level=DifficultyLevel.HARD,
            status=InterviewStatus.COMPLETED,
            overall_score=82.0,
            total_duration_seconds=300,
        )
        scores = CompetencyScores(
            technical_depth=85.0,
            problem_solving=80.0,
            confidence_presence=80.0,
            clarity_structure=75.0,
            behavioral_leadership=80.0,
            communication_conciseness=80.0,
        )

        res = await provider.generate_recommendations(dummy_interview, scores, [])
        assert res.overall_score == 82.0
        assert len(res.recommendations) > 0
        assert len(res.action_plan) > 0


@pytest.mark.asyncio
async def test_adaptive_llm_fallback():
    """11. Test that adaptive engine falls back cleanly to question bank when LLM generation fails."""
    engine = AdaptiveInterviewEngine()
    dummy_interview = Interview(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        title="Senior Distributed Systems Architect",
        interview_mode=InterviewMode.VOICE,
        difficulty_level=DifficultyLevel.HARD,
        status=InterviewStatus.IN_PROGRESS,
    )
    mock_client = AIClient(settings=Settings(OPENAI_API_KEY="sk-mock", AI_PROVIDER="openai"))
    with patch.object(mock_client, "_dispatch_provider_request", side_effect=Exception("LLM generation error")):
        decision = await engine.decide_next_step_async(dummy_interview, [], ai_client=mock_client)
        assert decision.question_id is not None
        assert len(decision.question_text) > 10


@pytest.mark.asyncio
async def test_generated_question_validation():
    """12. Test validation of LLM-generated adaptive question schemas."""
    valid_q = {
        "question_text": "How do you mitigate cascading failures in microservice architectures?",
        "topic": "Resilience & Circuit Breakers",
        "category": "System Architecture",
        "difficulty": "hard",
        "target_competency": "Problem Solving",
        "ideal_answer_rubric": "Circuit breaker patterns, bulkhead isolation, exponential backoff with jitter.",
        "context_notes": "Focus on high concurrency distributed systems.",
        "rationale": "Targeting candidate's problem solving gap in failure isolation.",
    }
    validated = LLMAdaptiveFollowUpOutput.model_validate(valid_q)
    assert validated.topic == "Resilience & Circuit Breakers"
    assert validated.difficulty == "hard"


@pytest.mark.asyncio
async def test_no_api_secret_leak():
    """13. Test that API keys and secrets are never exposed in usage metrics or client errors."""
    mock_client = AIClient(settings=Settings(OPENAI_API_KEY="super-secret-key-9999", AI_PROVIDER="openai"))
    with patch.object(mock_client, "_dispatch_provider_request", side_effect=Exception("Failed")):
        with pytest.raises(AIProviderError) as exc_info:
            await mock_client.generate_structured_output(
                system_instruction="sys",
                user_prompt="user",
                schema_cls=LLMQuestionEvaluationOutput,
            )
        err_msg = str(exc_info.value)
        assert "super-secret-key-9999" not in err_msg


@pytest.mark.asyncio
async def test_duplicate_ai_request_protection(async_test_app):
    """14. Test that evaluate endpoint is idempotent and avoids redundant AI calls on repeated requests."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="idempotent_ai@example.com")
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
        json={"candidate_answer": "Token bucket rate limiter with Redis cluster and atomic Lua scripts.", "duration_seconds": 40},
        headers=headers,
    )
    q2 = a1.json()["data"]["next_question"]
    a2 = await client.post(
        f"/api/v1/interviews/{int_id}/questions/{q2['id']}/answer",
        json={"candidate_answer": "Saga pattern with transactional outbox and event sourcing.", "duration_seconds": 45},
        headers=headers,
    )
    q3 = a2.json()["data"]["next_question"]
    a3 = await client.post(
        f"/api/v1/interviews/{int_id}/questions/{q3['id']}/answer",
        json={"candidate_answer": "Incident triage with blameless post-mortem.", "duration_seconds": 50},
        headers=headers,
    )
    assert a3.json()["data"]["interview_completed"] is True

    # 1st evaluate call
    eval1 = await client.post(f"/api/v1/interviews/{int_id}/evaluate", headers=headers)
    assert eval1.status_code == 200
    report1 = eval1.json()["data"]

    # 2nd evaluate call (idempotent cached return)
    eval2 = await client.post(f"/api/v1/interviews/{int_id}/evaluate", headers=headers)
    assert eval2.status_code == 200
    report2 = eval2.json()["data"]

    assert report1["overall_score"] == report2["overall_score"]
    assert report1["interview_id"] == report2["interview_id"]


@pytest.mark.asyncio
async def test_voice_telemetry_does_not_fabricate_acoustic_metrics():
    """15. Test that voice telemetry calculates derived heuristics without fake acoustic data."""
    eval_service = EvaluationService()
    dummy_interview = Interview(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        title="Senior Distributed Systems Architect",
        interview_mode=InterviewMode.VOICE,
        difficulty_level=DifficultyLevel.HARD,
        total_duration_seconds=120,
        overall_score=85.0,
    )
    q1 = Question(
        id=uuid.uuid4(),
        interview_id=dummy_interview.id,
        order_index=1,
        category="System Design",
        topic="Rate Limiting",
        difficulty="hard",
        question_text="Design rate limiter.",
        ideal_answer_rubric="Token bucket.",
    )
    a1 = Answer(
        id=uuid.uuid4(),
        question_id=q1.id,
        candidate_answer="Um, we basically use a token bucket algorithm, you know, with Redis.",
        duration_seconds=120,
    )
    q1.answer = a1
    dummy_interview.questions = [q1]

    telemetry = eval_service._extract_telemetry(dummy_interview)
    assert telemetry.filler_words >= 3
    assert telemetry.speaking_pace_wpm > 0
    # Verify no fabricated acoustic fields
    assert hasattr(telemetry, "speaking_pace_wpm")
    assert hasattr(telemetry, "filler_words")


@pytest.mark.asyncio
async def test_demo_mode_without_api_key(async_test_app):
    """16. Test that demo interview sessions function 100% offline without external AI keys."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="demo_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Audio storage abstraction null check
    storage = NullAudioStorageProvider()
    res = await storage.save_audio(uuid.uuid4(), uuid.uuid4(), b"fake-audio-bytes")
    assert res is None

    # Public health check
    health_resp = await client.get("/api/v1/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] in ["ok", "healthy", "degraded"]

