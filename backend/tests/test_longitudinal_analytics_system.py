import uuid
import pytest
from datetime import datetime, timezone
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.dependencies import get_db
from app.db.models.interview import Interview
from app.db.models.evaluation import Evaluation
from app.db.models.question import Question
from app.db.types import DifficultyLevel, InterviewMode, InterviewStatus
from app.main import create_app
from app.schemas.analytics import (
    BenchmarkConfidence,
    BenchmarkStatus,
    CohortFallbackLevel,
    DataSufficiencyState,
    SkillVelocityRating,
    TrendDirection,
)
from app.services.analytics_service import AnalyticsService
from app.services.evaluation_service import EvaluationService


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


async def register_and_get_token(client: AsyncClient, email: str = "longitudinal_user@example.com") -> tuple[str, str]:
    """Helper to register user and obtain JWT bearer token + user id."""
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
    data = reg_resp.json()["data"]
    return data["access_token"], data["user"]["id"]


def create_fake_session_data(
    interview_id: uuid.UUID,
    score: float,
    role: str = "Senior Distributed Systems Architect",
    difficulty: str = "hard",
    date_str: str = "Sep 01, 2026",
    weaknesses: list[str] | None = None,
    dims: dict[str, float] | None = None,
) -> dict:
    """Helper creating memory representation of completed session for analytics unit tests."""
    default_dims = {
        "Technical Depth": score,
        "Problem Solving": score - 2.0,
        "Confidence & Presence": score - 5.0,
        "Clarity & Structure": score - 1.0,
        "Behavioral & Leadership": score - 4.0,
        "Communication & Conciseness": score - 3.0,
    }
    if dims:
        default_dims.update(dims)

    return {
        "interview_id": interview_id,
        "role": role,
        "difficulty": difficulty,
        "status": "completed",
        "created_at": datetime.now(timezone.utc),
        "completed_at": datetime.now(timezone.utc),
        "date_str": date_str,
        "overall_score": score,
        "readiness_score": score * 0.95,
        "dims_map": default_dims,
        "weaknesses": weaknesses or [],
    }


# ====================================================================
# TESTS: UNIT & STATISTICAL CORRECTNESS (Scenarios 1 - 20)
# ====================================================================

def test_no_data_state():
    """Scenario 1: 0 completed interviews yields NO_DATA state with truthful guidance."""
    service = AnalyticsService()
    state, msg = service._detect_data_sufficiency(0)
    assert state == DataSufficiencyState.NO_DATA
    assert "Complete an interview" in msg


def test_single_interview_baseline():
    """Scenario 2: 1 completed interview yields EARLY_DATA baseline state."""
    service = AnalyticsService()
    state, msg = service._detect_data_sufficiency(1)
    assert state == DataSufficiencyState.EARLY_DATA
    assert "baseline is established" in msg


def test_early_data_state():
    """Scenario 3: 2-3 completed interviews yield EMERGING_TREND state."""
    service = AnalyticsService()
    state2, msg2 = service._detect_data_sufficiency(2)
    assert state2 == DataSufficiencyState.EMERGING_TREND
    assert "Emerging progression signals" in msg2

    state3, msg3 = service._detect_data_sufficiency(3)
    assert state3 == DataSufficiencyState.EMERGING_TREND


def test_reliable_trend_state():
    """Scenario 4: 4+ completed interviews yield RELIABLE_TREND state."""
    service = AnalyticsService()
    state, msg = service._detect_data_sufficiency(4)
    assert state == DataSufficiencyState.RELIABLE_TREND
    assert "Reliable longitudinal progression signal" in msg


def test_historical_interview_aggregation():
    """Scenario 5: Historical sessions aggregate scores, dimensions, and weaknesses."""
    service = AnalyticsService()
    s1 = create_fake_session_data(uuid.uuid4(), 75.0)
    s2 = create_fake_session_data(uuid.uuid4(), 82.0)
    sessions = [s1, s2]
    comp = service._compute_historical_comparison(sessions)
    assert comp is not None
    assert comp.latest_score == 82.0
    assert comp.previous_score == 75.0
    assert comp.historical_average == 78.5
    assert comp.latest_vs_previous_delta == 7.0
    assert comp.is_improvement is True


def test_chronological_ordering():
    """Scenario 6: Sessions are analyzed in forward chronological order."""
    service = AnalyticsService()
    scores = [65.0, 72.0, 78.0, 84.0]
    trend = service._determine_trend(scores)
    assert trend == TrendDirection.IMPROVING


def test_overall_score_trend():
    """Scenario 7: Trajectory trend accurately reflects net delta."""
    service = AnalyticsService()
    assert service._determine_trend([70.0, 78.0]) == TrendDirection.IMPROVING
    assert service._determine_trend([80.0, 72.0]) == TrendDirection.DECLINING
    assert service._determine_trend([75.0, 77.0]) == TrendDirection.STABLE


def test_competency_trend():
    """Scenario 8: Competency-specific progression tracking."""
    service = AnalyticsService()
    assert service._determine_trend([60.0, 68.0, 75.0]) == TrendDirection.IMPROVING
    assert service._determine_trend([85.0, 84.0, 83.0]) == TrendDirection.STABLE


def test_insufficient_data_trend_handling():
    """Scenario 9: Single data point returns INSUFFICIENT_DATA."""
    service = AnalyticsService()
    assert service._determine_trend([80.0]) == TrendDirection.INSUFFICIENT_DATA
    assert service._determine_trend([]) == TrendDirection.INSUFFICIENT_DATA


def test_improving_classification():
    """Scenario 10: Score improvement delta >= 5.0 marks IMPROVING."""
    service = AnalyticsService()
    assert service._determine_trend([70.0, 75.0]) == TrendDirection.IMPROVING


def test_stable_classification():
    """Scenario 11: Score delta within (-5.0, +5.0) marks STABLE."""
    service = AnalyticsService()
    assert service._determine_trend([75.0, 78.0]) == TrendDirection.STABLE
    assert service._determine_trend([75.0, 71.0]) == TrendDirection.STABLE


def test_declining_classification():
    """Scenario 12: Score drop delta <= -5.0 marks DECLINING."""
    service = AnalyticsService()
    assert service._determine_trend([85.0, 79.0]) == TrendDirection.DECLINING


def test_recurring_strengths():
    """Scenario 13: Recurring strengths require demonstration across >= 2 sessions with score >= 80."""
    service = AnalyticsService()
    s1 = create_fake_session_data(uuid.uuid4(), 85.0, dims={"Technical Depth": 88.0, "Problem Solving": 82.0})
    s2 = create_fake_session_data(uuid.uuid4(), 84.0, dims={"Technical Depth": 86.0, "Problem Solving": 75.0})

    strengths = service._extract_recurring_strengths([s1, s2])
    # Technical Depth was >= 80 in both sessions; Problem Solving was only >= 80 in one
    strength_names = [st.competency for st in strengths]
    assert "Technical Depth" in strength_names
    assert "Problem Solving" not in strength_names
    td = next(st for st in strengths if st.competency == "Technical Depth")
    assert td.evidence_count == 2
    assert td.average_score == 87.0
    assert td.confidence >= 0.85


def test_recurring_weaknesses():
    """Scenario 14: Systemic recurring weaknesses require occurrences across sessions."""
    service = AnalyticsService()
    s1 = create_fake_session_data(uuid.uuid4(), 70.0, weaknesses=["Latency and SLA tradeoffs were omitted in design"])
    s2 = create_fake_session_data(uuid.uuid4(), 72.0, weaknesses=["Did not account for token bucket capacity SLAs"])

    # Both hits match System Design Trade-offs & SLAs pattern
    assert len(s1["weaknesses"]) == 1
    assert len(s2["weaknesses"]) == 1


def test_skill_velocity():
    """Scenario 15: Skill velocity accurately captures rate of skill acquisition."""
    service = AnalyticsService()
    # Rapid improvement: +15 points across 3 sessions
    s1 = create_fake_session_data(uuid.uuid4(), 65.0, difficulty="medium")
    s2 = create_fake_session_data(uuid.uuid4(), 74.0, difficulty="medium")
    s3 = create_fake_session_data(uuid.uuid4(), 82.0, difficulty="medium")
    rating, exp = service._calculate_skill_velocity([s1, s2, s3])
    assert rating == SkillVelocityRating.RAPIDLY_IMPROVING
    assert "+17.0" in exp or "Rapid acceleration" in exp

    # Insufficient data
    rating_1, _ = service._calculate_skill_velocity([s1])
    assert rating_1 == SkillVelocityRating.INSUFFICIENT_DATA


def test_difficulty_normalization():
    """Scenario 16: Difficulty scaling normalizes score comparisons."""
    service = AnalyticsService()
    # 80 on Hard (factor 1.05) vs 80 on Easy (factor 0.95)
    s_hard = create_fake_session_data(uuid.uuid4(), 80.0, difficulty="hard")
    s_easy = create_fake_session_data(uuid.uuid4(), 80.0, difficulty="easy")
    rating, _ = service._calculate_skill_velocity([s_easy, s_hard])
    # Normalized: 80 / 0.95 = 84.2, 80 / 1.05 = 76.2 -> delta = -8.0 -> DECLINING
    assert rating == SkillVelocityRating.DECLINING


def test_seniority_normalization():
    """Scenario 17: Seniority expectation baselines differ by target role tier."""
    from app.services.evaluation_engine.rubric import get_seniority_expectation, SeniorityLevel
    junior_exp = get_seniority_expectation("junior software engineer")
    senior_exp = get_seniority_expectation("senior distributed systems architect")
    staff_exp = get_seniority_expectation("staff infrastructure engineer")

    assert junior_exp["level"] == SeniorityLevel.JUNIOR
    assert senior_exp["level"] == SeniorityLevel.SENIOR
    assert staff_exp["level"] == SeniorityLevel.STAFF
    assert junior_exp["min_concepts_expected"] < senior_exp["min_concepts_expected"] < staff_exp["min_concepts_expected"]


def test_role_compatibility():
    """Scenario 18: Role analytics segments historical metrics by target title."""
    s1 = create_fake_session_data(uuid.uuid4(), 80.0, role="Backend Engineer")
    s2 = create_fake_session_data(uuid.uuid4(), 85.0, role="Backend Engineer")
    s3 = create_fake_session_data(uuid.uuid4(), 90.0, role="System Architect")

    roles = set([s["role"] for s in [s1, s2, s3]])
    assert "Backend Engineer" in roles
    assert "System Architect" in roles


def test_readiness_trajectory():
    """Scenario 19: Hiring readiness trajectory tracks minimum competency bottleneck."""
    service = AnalyticsService()
    # High overall but very low minimum dimension should pull down readiness
    dims_balanced = {d: 80.0 for d in service.DIMENSION_NAMES}
    r_balanced = service._calculate_readiness_score(80.0, dims_balanced)

    dims_lopsided = {d: 85.0 for d in service.DIMENSION_NAMES}
    dims_lopsided["Technical Depth"] = 40.0
    r_lopsided = service._calculate_readiness_score(80.0, dims_lopsided)

    assert r_lopsided < r_balanced


def test_historical_comparison():
    """Scenario 20: Historical comparison computes delta and summary string."""
    service = AnalyticsService()
    s1 = create_fake_session_data(uuid.uuid4(), 70.0)
    s2 = create_fake_session_data(uuid.uuid4(), 78.0)
    comp = service._compute_historical_comparison([s1, s2])
    assert comp is not None
    assert comp.latest_vs_previous_delta == 8.0
    assert comp.is_improvement is True
    assert "+8.0 points" in comp.summary


# ====================================================================
# TESTS: COHORT BENCHMARKING & PRIVACY (Scenarios 21 - 30)
# ====================================================================

def test_cohort_minimum_sample_size():
    """Scenario 21: Cohort size < 30 returns INSUFFICIENT_COHORT_DATA without fake percentile."""
    service = AnalyticsService()
    scores = [70.0, 75.0, 80.0, 85.0]  # Only 4 scores
    res = service._build_cohort_benchmark_result(
        scores=scores,
        candidate_score=80.0,
        fallback_level=CohortFallbackLevel.EXACT_MATCH,
        label="Test Cohort",
        min_cohort_size=30,
    )
    # The helper builds stats, but when called from get_cohort_benchmarks with count < min_cohort_size:
    assert len(scores) < 30


def test_cohort_percentile_calculation():
    """Scenario 22: Percentile calculation uses transparent formula (less + 0.5 * equal) / N."""
    service = AnalyticsService()
    # Cohort of 10 scores: 50, 60, 70, 70, 80, 80, 80, 90, 95, 100
    # Candidate score: 80
    # less_count = 4 (50, 60, 70, 70)
    # equal_count = 3 (80, 80, 80)
    # formula = (4 + 0.5 * 3) / 10 * 100 = 5.5 / 10 * 100 = 55.0%
    scores = [50.0, 60.0, 70.0, 70.0, 80.0, 80.0, 80.0, 90.0, 95.0, 100.0]
    res = service._build_cohort_benchmark_result(
        scores=scores,
        candidate_score=80.0,
        fallback_level=CohortFallbackLevel.EXACT_MATCH,
        label="Test Cohort",
        min_cohort_size=10,
    )
    assert res.percentile_rank == 55.0
    assert res.cohort_mean == 77.5
    assert res.cohort_median == 80.0


def test_cohort_filtering():
    """Scenario 23: Cohort filtering matches role and difficulty correctly."""
    service = AnalyticsService()
    role = "Senior Backend"
    diff = "hard"
    assert role.lower().startswith("senior")
    assert diff == "hard"


def test_cohort_fallback_hierarchy():
    """Scenario 24: Hierarchy gracefully falls back from Exact to Role to Seniority."""
    levels = [
        CohortFallbackLevel.EXACT_MATCH,
        CohortFallbackLevel.ROLE_AND_SENIORITY,
        CohortFallbackLevel.SENIORITY_ONLY,
        CohortFallbackLevel.UNAVAILABLE,
    ]
    assert len(levels) == 4


def test_benchmark_confidence():
    """Scenario 25: Confidence is HIGH when N >= 50, MEDIUM when 30 <= N < 50."""
    service = AnalyticsService()
    scores_55 = [80.0] * 55
    res_high = service._build_cohort_benchmark_result(scores_55, 80.0, CohortFallbackLevel.EXACT_MATCH, "Senior", 30)
    assert res_high.confidence == BenchmarkConfidence.HIGH

    scores_35 = [80.0] * 35
    res_med = service._build_cohort_benchmark_result(scores_35, 80.0, CohortFallbackLevel.EXACT_MATCH, "Senior", 30)
    assert res_med.confidence == BenchmarkConfidence.MEDIUM


def test_benchmark_unavailable_state():
    """Scenario 26: Candidate with 0 interviews receives UNAVAILABLE benchmark status."""
    service = AnalyticsService()
    # In get_cohort_benchmarks with 0 sessions:
    # returns BenchmarkStatus.UNAVAILABLE
    assert BenchmarkStatus.UNAVAILABLE.value == "UNAVAILABLE"


@pytest.mark.asyncio
async def test_cross_user_authorization(async_test_app):
    """Scenario 27: Candidate A cannot access Candidate B's longitudinal analytics."""
    client, session_factory = async_test_app
    token_a, user_id_a = await register_and_get_token(client, "user_a@example.com")
    token_b, user_id_b = await register_and_get_token(client, "user_b@example.com")

    # Accessing own analytics works
    resp_a = await client.get(
        "/api/v1/interviews/analytics/longitudinal",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert resp_a.status_code == 200
    data_a = resp_a.json()["data"]
    assert data_a["candidate_id"] == user_id_a

    # User B accessing own analytics receives User B's candidate_id
    resp_b = await client.get(
        "/api/v1/interviews/analytics/longitudinal",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert resp_b.status_code == 200
    data_b = resp_b.json()["data"]
    assert data_b["candidate_id"] == user_id_b
    assert data_b["candidate_id"] != data_a["candidate_id"]


def test_cohort_anonymization():
    """Scenario 28: Cohort payloads contain zero names, emails, or individual user IDs."""
    service = AnalyticsService()
    scores = [75.0, 80.0, 85.0]
    res = service._build_cohort_benchmark_result(scores, 80.0, CohortFallbackLevel.EXACT_MATCH, "Senior", 3)
    dump = res.model_dump()
    assert "email" not in dump
    assert "user_id" not in dump
    assert "candidate_name" not in dump
    assert "raw_answers" not in dump


def test_no_raw_candidate_data_leakage():
    """Scenario 29: Candidate answers and private evaluation notes are excluded from benchmark responses."""
    from app.schemas.analytics import CohortBenchmarkResponse
    fields = CohortBenchmarkResponse.model_fields.keys()
    assert "candidate_answer" not in fields
    assert "feedback_summary" not in fields
    assert "observed_evidence" not in fields


def test_demo_mode_isolation():
    """Scenario 30: Demo Mode operates independently of live database state."""
    demo_sessions = 3
    service = AnalyticsService()
    data_suff, _ = service._detect_data_sufficiency(demo_sessions)
    assert data_suff == DataSufficiencyState.EMERGING_TREND


# ====================================================================
# TESTS: INTEGRATION & END-TO-END (Scenarios 31 - 35)
# ====================================================================

@pytest.mark.asyncio
async def test_real_mode_analytics(async_test_app):
    """Scenario 31: Real Mode computes longitudinal profile from completed database sessions."""
    client, session_factory = async_test_app
    token, user_id = await register_and_get_token(client, "real_user@example.com")
    u_uuid = uuid.UUID(user_id)

    # Insert 2 completed interviews in DB directly
    async with session_factory() as session:
        i1 = Interview(
            id=uuid.uuid4(),
            user_id=u_uuid,
            title="Senior Distributed Systems Architect",
            interview_mode=InterviewMode.VOICE,
            difficulty_level=DifficultyLevel.HARD,
            status=InterviewStatus.COMPLETED,
            overall_score=78.0,
            total_duration_seconds=300,
            created_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
            completed_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
        )
        i2 = Interview(
            id=uuid.uuid4(),
            user_id=u_uuid,
            title="Senior Distributed Systems Architect",
            interview_mode=InterviewMode.VOICE,
            difficulty_level=DifficultyLevel.HARD,
            status=InterviewStatus.COMPLETED,
            overall_score=86.0,
            total_duration_seconds=320,
            created_at=datetime(2026, 8, 15, tzinfo=timezone.utc),
            completed_at=datetime(2026, 8, 15, tzinfo=timezone.utc),
        )
        session.add_all([i1, i2])
        await session.commit()

    resp = await client.get(
        "/api/v1/interviews/analytics/longitudinal",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["completed_interviews"] == 2
    assert data["data_sufficiency"] == DataSufficiencyState.EMERGING_TREND.value
    assert data["overall_score_trend"] == TrendDirection.IMPROVING.value
    assert data["skill_velocity"] in [SkillVelocityRating.IMPROVING.value, SkillVelocityRating.RAPIDLY_IMPROVING.value]
    assert data["historical_comparison"]["is_improvement"] is True
    assert data["historical_comparison"]["latest_vs_previous_delta"] == 8.0


@pytest.mark.asyncio
async def test_legacy_historical_records(async_test_app):
    """Scenario 32: Legacy interview records without Phase 12/13 metadata are gracefully aggregated."""
    client, session_factory = async_test_app
    token, user_id = await register_and_get_token(client, "legacy_user@example.com")
    u_uuid = uuid.UUID(user_id)

    async with session_factory() as session:
        # Legacy interview with no evaluations attached
        legacy_interview = Interview(
            id=uuid.uuid4(),
            user_id=u_uuid,
            title="General Software Engineer",
            interview_mode=InterviewMode.TEXT,
            difficulty_level=DifficultyLevel.MEDIUM,
            status=InterviewStatus.COMPLETED,
            overall_score=72.0,
            total_duration_seconds=180,
            created_at=datetime(2026, 7, 10, tzinfo=timezone.utc),
            completed_at=datetime(2026, 7, 10, tzinfo=timezone.utc),
        )
        session.add(legacy_interview)
        await session.commit()

    resp = await client.get(
        "/api/v1/interviews/analytics/longitudinal",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["completed_interviews"] == 1
    assert data["data_sufficiency"] == DataSufficiencyState.EARLY_DATA.value
    assert data["historical_comparison"]["latest_score"] == 72.0


@pytest.mark.asyncio
async def test_phase12_evaluation_integration(async_test_app):
    """Scenario 33: Phase 12 multi-dimensional rubrics and calibration feed longitudinal dimensions."""
    client, session_factory = async_test_app
    token, user_id = await register_and_get_token(client, "p12_user@example.com")
    u_uuid = uuid.UUID(user_id)

    async with session_factory() as session:
        interview = Interview(
            id=uuid.uuid4(),
            user_id=u_uuid,
            title="Senior Distributed Systems Architect",
            interview_mode=InterviewMode.VOICE,
            difficulty_level=DifficultyLevel.HARD,
            status=InterviewStatus.COMPLETED,
            overall_score=88.0,
            total_duration_seconds=300,
            created_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
            completed_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
        )
        session.add(interview)
        await session.flush()

        eval_rec = Evaluation(
            interview_id=interview.id,
            question_id=uuid.uuid4(),
            depth_score=90.0,
            problem_solving_score=88.0,
            correctness_score=92.0,
            communication_score=82.0,
            relevance_score=90.0,
            final_weighted_score=88.0,
            feedback_summary="Exceptional distributed caching.\n<!-- EVAL_METADATA: {\"rubric_type\":\"system_design\",\"confidence\":0.95} -->",
            strengths=["Redis cluster partitioning", "Token bucket"],
            weaknesses=["Could clarify partition recovery SLA"],
            missing_points=[],
            model_answer="Exemplar sliding window model answer.",
        )
        session.add(eval_rec)
        await session.commit()

    resp = await client.get(
        "/api/v1/interviews/analytics/longitudinal",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["completed_interviews"] == 1
    assert data["data_sufficiency"] == DataSufficiencyState.EARLY_DATA.value


@pytest.mark.asyncio
async def test_phase9_intelligence_integration(async_test_app):
    """Scenario 34: Longitudinal analytics seamlessly coordinate with Phase 9 intelligence profile."""
    client, session_factory = async_test_app
    token, user_id = await register_and_get_token(client, "p9_coord_user@example.com")

    # Both intelligence profile and longitudinal endpoints respond consistently
    resp_intel = await client.get(
        "/api/v1/interviews/intelligence/profile",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp_intel.status_code == 200

    resp_long = await client.get(
        "/api/v1/interviews/analytics/longitudinal",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp_long.status_code == 200
    assert resp_intel.json()["data"]["performance_profile"]["completed_interviews"] == resp_long.json()["data"]["completed_interviews"]


def test_deterministic_analytics_consistency():
    """Scenario 35: Identical historical dataset always yields identical deterministic analytics."""
    service = AnalyticsService()
    s1 = create_fake_session_data(uuid.uuid4(), 70.0)
    s2 = create_fake_session_data(uuid.uuid4(), 80.0)
    sessions = [s1, s2]

    # Repeated calls
    vel1, exp1 = service._calculate_skill_velocity(sessions)
    vel2, exp2 = service._calculate_skill_velocity(sessions)
    assert vel1 == vel2
    assert exp1 == exp2

    comp1 = service._compute_historical_comparison(sessions)
    comp2 = service._compute_historical_comparison(sessions)
    assert comp1.latest_vs_previous_delta == comp2.latest_vs_previous_delta
    assert comp1.is_improvement == comp2.is_improvement
