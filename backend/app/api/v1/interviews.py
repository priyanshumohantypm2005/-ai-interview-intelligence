import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.dependencies import get_db
from app.db.models.user import User
from app.dependencies.auth import get_current_active_user
from app.dependencies.common import (
    get_analytics_service,
    get_candidate_intelligence_service,
    get_evaluation_service,
    get_interview_service,
    get_recommendation_service,
)
from app.schemas.analytics import (
    CohortBenchmarkResponse,
    CompetencyTrendResponse,
    LongitudinalProfile,
    PaginatedInterviewHistory,
    PerformanceSummary,
    ProgressAnalyticsResponse,
    RecurringWeakness,
    RoleAnalyticsItem,
    ScoreTrendPoint,
)
from app.schemas.common import APIResponse
from app.schemas.evaluation import InterviewReportResponse, QuestionEvaluationResponse
from app.schemas.intelligence import (
    CandidateIntelligenceProfile,
    CoachChatRequest,
    CoachChatResponse,
    InterviewPlanResponse,
)
from app.schemas.interview import (
    AdaptiveDecisionResponse,
    AnswerSubmissionRequest,
    AnswerSubmissionResponse,
    CurrentQuestionResponse,
    InterviewCreateRequest,
    InterviewResponseData,
    StartInterviewResponse,
)

from app.schemas.recommendation import (
    InterviewRecommendationResponse,
    ReadinessResponse,
)
from app.services.analytics_service import AnalyticsService
from app.services.evaluation_service import EvaluationService
from app.services.intelligence_service import CandidateIntelligenceService
from app.services.interview_service import InterviewService
from app.services.recommendation_service import RecommendationService


router = APIRouter(prefix="/interviews", tags=["Interviews"])


@router.post(
    "",
    response_model=APIResponse[InterviewResponseData],
    status_code=status.HTTP_201_CREATED,
    summary="Create Interview Session",
    description="Initialize a new mock interview session with specified role, mode, and difficulty level.",
)
async def create_interview(
    request: InterviewCreateRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[InterviewService, Depends(get_interview_service)],
) -> APIResponse[InterviewResponseData]:
    """Create a new mock interview session associated with the authenticated user."""
    created_interview = await service.create_interview(
        db=db,
        request=request,
        user_id=current_user.id,
    )
    return APIResponse(
        data=created_interview,
        message="Interview session initialized successfully.",
    )


@router.get(
    "",
    response_model=APIResponse[list[InterviewResponseData]],
    status_code=status.HTTP_200_OK,
    summary="List User Interviews",
    description="Retrieve recent interview sessions created by the authenticated candidate.",
)
async def list_interviews(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[InterviewService, Depends(get_interview_service)],
    limit: Annotated[int, Query(ge=1, le=50, description="Max interviews to return")] = 20,
) -> APIResponse[list[InterviewResponseData]]:
    """List recent interviews for authenticated user."""
    interviews = await service.list_user_interviews(
        db=db,
        user_id=current_user.id,
        limit=limit,
    )
    return APIResponse(
        data=interviews,
        message="User interviews retrieved successfully.",
    )


@router.get(
    "/history",
    response_model=APIResponse[PaginatedInterviewHistory],
    status_code=status.HTTP_200_OK,
    summary="Get Paginated Interview History",
    description="Retrieve paginated list of candidate interview history records with completion status and scores.",
)
async def get_interview_history(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 10,
) -> APIResponse[PaginatedInterviewHistory]:
    """Retrieve paginated interview history for the authenticated user."""
    history = await service.get_interview_history(
        db=db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
    )
    return APIResponse(
        data=history,
        message="Interview history retrieved successfully.",
    )


@router.get(
    "/analytics/summary",
    response_model=APIResponse[PerformanceSummary],
    status_code=status.HTTP_200_OK,
    summary="Get Performance Summary",
    description="Retrieve high-level KPI performance summary, averages, and longitudinal trend status.",
)
async def get_performance_summary(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> APIResponse[PerformanceSummary]:
    """Retrieve longitudinal performance summary KPIs for the authenticated candidate."""
    summary_data = await service.get_performance_summary(
        db=db,
        user_id=current_user.id,
    )
    return APIResponse(
        data=summary_data,
        message="Performance summary retrieved successfully.",
    )


@router.get(
    "/analytics/score-trend",
    response_model=APIResponse[list[ScoreTrendPoint]],
    status_code=status.HTTP_200_OK,
    summary="Get Score Trend Series",
    description="Retrieve chronological overall score and readiness progression series for line charting.",
)
async def get_score_trend(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
    limit: Annotated[int, Query(ge=1, le=100, description="Max trend points")] = 20,
) -> APIResponse[list[ScoreTrendPoint]]:
    """Retrieve chronological score trajectory points."""
    trend = await service.get_score_trend(
        db=db,
        user_id=current_user.id,
        limit=limit,
    )
    return APIResponse(
        data=trend,
        message="Score trend series retrieved successfully.",
    )


@router.get(
    "/analytics/competency-trends",
    response_model=APIResponse[CompetencyTrendResponse],
    status_code=status.HTTP_200_OK,
    summary="Get 6-Competency Trends",
    description="Retrieve longitudinal trend metrics and trajectory points for all six competency dimensions.",
)
async def get_competency_trends(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
    limit: Annotated[int, Query(ge=1, le=100, description="Max trend points")] = 20,
) -> APIResponse[CompetencyTrendResponse]:
    """Retrieve six-dimension competency trends and data points."""
    competency_trends = await service.get_competency_trends(
        db=db,
        user_id=current_user.id,
        limit=limit,
    )
    return APIResponse(
        data=competency_trends,
        message="Competency trends retrieved successfully.",
    )


@router.get(
    "/analytics/roles",
    response_model=APIResponse[list[RoleAnalyticsItem]],
    status_code=status.HTTP_200_OK,
    summary="Get Role Analytics",
    description="Retrieve aggregated performance breakdowns grouped by target job role.",
)
async def get_role_analytics(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> APIResponse[list[RoleAnalyticsItem]]:
    """Retrieve performance analytics segmented by role."""
    roles = await service.get_role_analytics(
        db=db,
        user_id=current_user.id,
    )
    return APIResponse(
        data=roles,
        message="Role analytics retrieved successfully.",
    )


@router.get(
    "/analytics/weaknesses",
    response_model=APIResponse[list[RecurringWeakness]],
    status_code=status.HTTP_200_OK,
    summary="Get Recurring Weaknesses",
    description="Retrieve detected systemic recurring gap patterns across evaluations.",
)
async def get_recurring_weaknesses(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> APIResponse[list[RecurringWeakness]]:
    """Retrieve detected recurring weakness patterns and recommended drills."""
    weaknesses = await service.get_recurring_weaknesses(
        db=db,
        user_id=current_user.id,
    )
    return APIResponse(
        data=weaknesses,
        message="Recurring weaknesses retrieved successfully.",
    )


@router.get(
    "/analytics/progress",
    response_model=APIResponse[ProgressAnalyticsResponse],
    status_code=status.HTTP_200_OK,
    summary="Get Complete Progress Report",
    description="Retrieve full consolidated performance dashboard payload for the main intelligence view.",
)
async def get_progress_analytics(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> APIResponse[ProgressAnalyticsResponse]:
    """Retrieve full consolidated performance analytics and progress tracking payload."""
    progress = await service.get_progress_analytics(
        db=db,
        user_id=current_user.id,
    )
    return APIResponse(
        data=progress,
        message="Progress analytics report retrieved successfully.",
    )


@router.get(
    "/analytics/longitudinal",
    response_model=APIResponse[LongitudinalProfile],
    status_code=status.HTTP_200_OK,
    summary="Get Longitudinal Performance Profile",
    description="Retrieve multi-session progression trajectory, skill velocity, recurring patterns, and anonymized cohort benchmark.",
)
async def get_longitudinal_profile(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
    min_cohort_size: Annotated[int, Query(ge=1, le=100, description="Minimum cohort size for benchmark validity")] = 30,
) -> APIResponse[LongitudinalProfile]:
    """Retrieve canonical longitudinal candidate analytics with deterministic evidence grounding."""
    profile = await service.get_longitudinal_profile(
        db=db,
        user_id=current_user.id,
        min_cohort_size=min_cohort_size,
    )
    return APIResponse(
        data=profile,
        message="Longitudinal performance profile retrieved successfully.",
    )


@router.get(
    "/analytics/benchmarks",
    response_model=APIResponse[CohortBenchmarkResponse],
    status_code=status.HTTP_200_OK,
    summary="Get Anonymized Cohort Benchmarks",
    description="Retrieve privacy-safe statistical peer benchmark comparison enforcing minimum cohort size rules.",
)
async def get_cohort_benchmarks(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
    role: Annotated[str | None, Query(description="Target role filter")] = None,
    seniority: Annotated[str | None, Query(description="Target seniority filter")] = None,
    difficulty: Annotated[str | None, Query(description="Target difficulty filter")] = None,
    min_cohort_size: Annotated[int, Query(ge=1, le=100, description="Minimum cohort size required")] = 30,
) -> APIResponse[CohortBenchmarkResponse]:
    """Retrieve privacy-safe cohort benchmark results with fallback hierarchy."""
    benchmark = await service.get_cohort_benchmarks(
        db=db,
        user_id=current_user.id,
        role=role,
        seniority=seniority,
        difficulty=difficulty,
        min_cohort_size=min_cohort_size,
    )
    return APIResponse(
        data=benchmark,
        message="Cohort benchmark comparison retrieved successfully.",
    )


# ============================================================
# PHASE 9: CANDIDATE INTELLIGENCE & PERSONALIZATION ENDPOINTS
# ============================================================

@router.get(
    "/intelligence/profile",
    response_model=APIResponse[CandidateIntelligenceProfile],
    status_code=status.HTTP_200_OK,
    summary="Get Candidate Intelligence Profile",
    description="Retrieve comprehensive, reusable candidate intelligence profile derived strictly from persisted history.",
)
async def get_candidate_intelligence_profile(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[CandidateIntelligenceService, Depends(get_candidate_intelligence_service)],
) -> APIResponse[CandidateIntelligenceProfile]:
    """Retrieve candidate intelligence profile with calibrated truthfulness and zero fabrication."""
    profile = await service.get_candidate_profile(
        db=db,
        user_id=current_user.id,
    )
    return APIResponse(
        data=profile,
        message="Candidate intelligence profile retrieved successfully.",
    )


@router.get(
    "/intelligence/plan",
    response_model=APIResponse[InterviewPlanResponse],
    status_code=status.HTTP_200_OK,
    summary="Get Personalized Interview Plan",
    description="Generate tailored interview strategy targeting verified competency gaps with anti-repetition filtering.",
)
async def get_personalized_interview_plan(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[CandidateIntelligenceService, Depends(get_candidate_intelligence_service)],
    role: Annotated[str, Query(description="Target role for planned interview")] = "Senior Distributed Systems Architect",
    difficulty: Annotated[str, Query(description="Starting difficulty level")] = "medium",
) -> APIResponse[InterviewPlanResponse]:
    """Retrieve personalized interview strategy plan for target role."""
    plan = await service.generate_interview_plan(
        db=db,
        user_id=current_user.id,
        role=role,
        difficulty=difficulty,
    )
    return APIResponse(
        data=plan,
        message="Personalized interview plan generated successfully.",
    )


@router.post(
    "/intelligence/coach/chat",
    response_model=APIResponse[CoachChatResponse],
    status_code=status.HTTP_200_OK,
    summary="AI Coach Context-Aware Chat",
    description="Send question to AI Coach grounded strictly in candidate verified interview performance history.",
)
async def coach_chat(
    request: CoachChatRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[CandidateIntelligenceService, Depends(get_candidate_intelligence_service)],
) -> APIResponse[CoachChatResponse]:
    """Execute AI Coach interaction using candidate history and verified performance."""
    coach_reply = await service.handle_coach_chat(
        db=db,
        user_id=current_user.id,
        message=request.message,
    )
    return APIResponse(
        data=coach_reply,
        message="Coach consultation response generated successfully.",
    )



@router.get(
    "/{interview_id}",

    response_model=APIResponse[InterviewResponseData],
    status_code=status.HTTP_200_OK,
    summary="Get Interview Details",
    description="Retrieve status and metadata for a specific interview session.",
)
async def get_interview(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[InterviewService, Depends(get_interview_service)],
) -> APIResponse[InterviewResponseData]:
    """Retrieve details for a single interview session."""
    interview = await service.get_interview_by_id(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=interview,
        message="Interview details retrieved successfully.",
    )


@router.post(
    "/{interview_id}/start",
    response_model=APIResponse[StartInterviewResponse],
    status_code=status.HTTP_200_OK,
    summary="Start Interview Session",
    description="Transition interview from CREATED to IN_PROGRESS and retrieve the first question.",
)
async def start_interview(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[InterviewService, Depends(get_interview_service)],
) -> APIResponse[StartInterviewResponse]:
    """Start an interview session and fetch its first active question."""
    session_data = await service.start_interview(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=session_data,
        message="Interview session started successfully.",
    )


@router.get(
    "/{interview_id}/current-question",
    response_model=APIResponse[CurrentQuestionResponse],
    status_code=status.HTTP_200_OK,
    summary="Get Current Question",
    description="Retrieve the active unanswered question for an in-progress interview session.",
)
async def get_current_question(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[InterviewService, Depends(get_interview_service)],
) -> APIResponse[CurrentQuestionResponse]:
    """Retrieve the current active question for resume or progression."""
    current_q_data = await service.get_current_question(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=current_q_data,
        message="Current interview question retrieved successfully.",
    )


@router.post(
    "/{interview_id}/questions/{question_id}/answer",
    response_model=APIResponse[AnswerSubmissionResponse],
    status_code=status.HTTP_200_OK,
    summary="Submit Question Answer",
    description="Submit candidate response for the current question and progress to the next question.",
)
async def submit_answer(
    interview_id: uuid.UUID,
    question_id: uuid.UUID,
    request: AnswerSubmissionRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[InterviewService, Depends(get_interview_service)],
) -> APIResponse[AnswerSubmissionResponse]:
    """Submit candidate response to active question and obtain next question or completion signal."""
    submission_data = await service.submit_answer(
        db=db,
        interview_id=interview_id,
        question_id=question_id,
        request=request,
        user_id=current_user.id,
    )
    return APIResponse(
        data=submission_data,
        message="Answer submitted successfully.",
    )


@router.post(
    "/{interview_id}/next-question",
    response_model=APIResponse[AdaptiveDecisionResponse],
    status_code=status.HTTP_200_OK,
    summary="Get Next Adaptive Question Decision",
    description="Explicitly request the next dynamically calibrated question from the Adaptive Interview Engine.",
)
async def get_next_adaptive_question(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[InterviewService, Depends(get_interview_service)],
) -> APIResponse[AdaptiveDecisionResponse]:
    """Retrieve next adaptive question based on running telemetry and competency gaps."""
    decision = await service.get_next_adaptive_question(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=decision,
        message="Next adaptive question evaluated successfully.",
    )


@router.post(
    "/{interview_id}/cancel",

    response_model=APIResponse[InterviewResponseData],
    status_code=status.HTTP_200_OK,
    summary="Cancel Interview Session",
    description="Cancel an active or created interview session.",
)
async def cancel_interview(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[InterviewService, Depends(get_interview_service)],
) -> APIResponse[InterviewResponseData]:
    """Cancel an ongoing interview session."""
    cancelled_interview = await service.cancel_interview(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=cancelled_interview,
        message="Interview session cancelled.",
    )


@router.post(
    "/{interview_id}/evaluate",
    response_model=APIResponse[InterviewReportResponse],
    status_code=status.HTTP_200_OK,
    summary="Evaluate Completed Interview",
    description="Run multi-dimensional AI evaluation on all answered questions in a completed interview session.",
)
async def evaluate_interview(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[EvaluationService, Depends(get_evaluation_service)],
) -> APIResponse[InterviewReportResponse]:
    """Execute evaluation and generate diagnostic report for completed session."""
    report = await service.evaluate_interview(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=report,
        message="Interview evaluation completed successfully.",
    )


@router.get(
    "/{interview_id}/report",
    response_model=APIResponse[InterviewReportResponse],
    status_code=status.HTTP_200_OK,
    summary="Get Interview Diagnostic Report",
    description="Retrieve comprehensive diagnostic report with competency dimension scores, strengths, and roadmap.",
)
async def get_interview_report(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[EvaluationService, Depends(get_evaluation_service)],
) -> APIResponse[InterviewReportResponse]:
    """Retrieve full evaluation report for an interview session."""
    report = await service.get_interview_report(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=report,
        message="Diagnostic report retrieved successfully.",
    )


@router.get(
    "/{interview_id}/evaluations",
    response_model=APIResponse[list[QuestionEvaluationResponse]],
    status_code=status.HTTP_200_OK,
    summary="Get Question Evaluations",
    description="Retrieve raw per-question evaluation breakdown records for an interview session.",
)
async def get_interview_evaluations(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[EvaluationService, Depends(get_evaluation_service)],
) -> APIResponse[list[QuestionEvaluationResponse]]:
    """Retrieve per-question evaluation records for an interview session."""
    evaluations = await service.get_interview_evaluations(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=evaluations,
        message="Question evaluations retrieved successfully.",
    )


@router.post(
    "/{interview_id}/recommendations",
    response_model=APIResponse[InterviewRecommendationResponse],
    status_code=status.HTTP_200_OK,
    summary="Generate Coaching Recommendations",
    description="Generate personalized coaching recommendations, gap analysis, and tailored action plan for completed interview.",
)
async def generate_interview_recommendations(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[RecommendationService, Depends(get_recommendation_service)],
) -> APIResponse[InterviewRecommendationResponse]:
    """Generate comprehensive personalized recommendations and tailored action plan."""
    recommendations = await service.generate_recommendations(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=recommendations,
        message="Personalized coaching recommendations generated successfully.",
    )


@router.get(
    "/{interview_id}/recommendations",
    response_model=APIResponse[InterviewRecommendationResponse],
    status_code=status.HTTP_200_OK,
    summary="Get Coaching Recommendations",
    description="Retrieve personalized coaching recommendation report for completed interview session.",
)
async def get_interview_recommendations(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[RecommendationService, Depends(get_recommendation_service)],
) -> APIResponse[InterviewRecommendationResponse]:
    """Retrieve coaching recommendation report for an interview session."""
    recommendations = await service.get_recommendations(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=recommendations,
        message="Coaching recommendations retrieved successfully.",
    )


@router.get(
    "/{interview_id}/readiness",
    response_model=APIResponse[ReadinessResponse],
    status_code=status.HTTP_200_OK,
    summary="Get Interview Readiness",
    description="Retrieve concise interview readiness diagnostic score and key risk areas.",
)
async def get_interview_readiness(
    interview_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    service: Annotated[RecommendationService, Depends(get_recommendation_service)],
) -> APIResponse[ReadinessResponse]:
    """Retrieve interview readiness evaluation and risk analysis."""
    readiness = await service.get_readiness(
        db=db,
        interview_id=interview_id,
        user_id=current_user.id,
    )
    return APIResponse(
        data=readiness,
        message="Interview readiness score retrieved successfully.",
    )


