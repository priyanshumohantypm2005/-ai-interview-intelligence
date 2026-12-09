import uuid
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.recommendation import ReadinessLevel


class TrendDirection(str, Enum):
    IMPROVING = "IMPROVING"
    STABLE = "STABLE"
    DECLINING = "DECLINING"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class DataSufficiencyState(str, Enum):
    NO_DATA = "NO_DATA"                 # 0 completed interviews
    EARLY_DATA = "EARLY_DATA"           # 1 completed interview: baseline established
    EMERGING_TREND = "EMERGING_TREND"   # 2-3 completed interviews
    RELIABLE_TREND = "RELIABLE_TREND"   # 4+ completed interviews


class SkillVelocityRating(str, Enum):
    RAPIDLY_IMPROVING = "RAPIDLY_IMPROVING"
    IMPROVING = "IMPROVING"
    STABLE = "STABLE"
    DECLINING = "DECLINING"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class BenchmarkStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    INSUFFICIENT_COHORT_DATA = "INSUFFICIENT_COHORT_DATA"
    UNAVAILABLE = "UNAVAILABLE"


class BenchmarkConfidence(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNAVAILABLE = "UNAVAILABLE"


class CohortFallbackLevel(str, Enum):
    EXACT_MATCH = "EXACT_MATCH"
    ROLE_AND_SENIORITY = "ROLE_AND_SENIORITY"
    SENIORITY_ONLY = "SENIORITY_ONLY"
    UNAVAILABLE = "UNAVAILABLE"


class WeaknessSeverity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class InterviewHistoryItem(BaseModel):
    """Summarized historical interview record for paginated history listings."""

    interview_id: uuid.UUID = Field(..., description="Unique interview identifier")
    created_at: datetime = Field(..., description="Interview creation timestamp")
    completed_at: datetime | None = Field(None, description="Interview completion timestamp")
    role: str = Field(..., description="Target job role")
    interview_mode: str = Field(..., description="Mode (text, voice, coding)")
    difficulty: str = Field(..., description="Difficulty level (easy, medium, hard)")
    status: str = Field(..., description="Session status (completed, in_progress, etc.)")
    duration_seconds: int = Field(..., ge=0, description="Total duration in seconds")
    overall_score: float | None = Field(None, ge=0.0, le=100.0, description="Overall evaluated score")
    readiness_score: float | None = Field(None, ge=0.0, le=100.0, description="Calculated readiness score")
    strongest_competency: str | None = Field(None, description="Highest-scoring competency dimension")
    weakest_competency: str | None = Field(None, description="Lowest-scoring competency dimension")

    model_config = ConfigDict(from_attributes=True)


class PaginatedInterviewHistory(BaseModel):
    """Paginated list of historical candidate interviews."""

    items: list[InterviewHistoryItem] = Field(default_factory=list, description="Page items")
    page: int = Field(..., ge=1, description="Current page index (1-based)")
    page_size: int = Field(..., ge=1, le=100, description="Number of items per page")
    total: int = Field(..., ge=0, description="Total matching records count")
    total_pages: int = Field(..., ge=0, description="Total number of pages")

    model_config = ConfigDict(from_attributes=True)


class PerformanceSummary(BaseModel):
    """Executive KPI aggregate summary of candidate performance over time."""

    total_interviews: int = Field(..., ge=0, description="Total interviews created")
    completed_interviews: int = Field(..., ge=0, description="Total evaluated completed interviews")
    average_score: float = Field(..., ge=0.0, le=100.0, description="Mean overall score")
    latest_score: float = Field(..., ge=0.0, le=100.0, description="Most recent session score")
    best_score: float = Field(..., ge=0.0, le=100.0, description="All-time high session score")
    score_change_from_previous: float = Field(..., description="Delta from previous completed session")
    average_readiness: float = Field(..., ge=0.0, le=100.0, description="Mean readiness score")
    latest_readiness: float = Field(..., ge=0.0, le=100.0, description="Most recent readiness score")
    strongest_competency: str = Field(..., description="All-time highest average competency")
    weakest_competency: str = Field(..., description="All-time lowest average competency")
    improvement_status: TrendDirection = Field(..., description="Longitudinal trend direction")
    practice_priority: str = Field(..., description="Recommended focus area")

    model_config = ConfigDict(from_attributes=True)


class ScoreTrendPoint(BaseModel):
    """Chronological score and readiness data point for trajectory line charting."""

    date: str = Field(..., description="Formatted timestamp (ISO or human readable)")
    interview_id: uuid.UUID = Field(..., description="Interview identifier")
    role: str = Field(..., description="Interview target role")
    overall_score: float = Field(..., ge=0.0, le=100.0, description="Interview overall score")
    readiness_score: float = Field(..., ge=0.0, le=100.0, description="Interview readiness score")

    model_config = ConfigDict(from_attributes=True)


class CompetencyTrendPoint(BaseModel):
    """Chronological 6-competency dimension data point for radar / multi-line charts."""

    date: str = Field(..., description="Formatted timestamp")
    interview_id: uuid.UUID = Field(..., description="Interview identifier")
    technical_depth: float = Field(..., ge=0.0, le=100.0)
    problem_solving: float = Field(..., ge=0.0, le=100.0)
    confidence_presence: float = Field(..., ge=0.0, le=100.0)
    clarity_structure: float = Field(..., ge=0.0, le=100.0)
    behavioral_leadership: float = Field(..., ge=0.0, le=100.0)
    communication_conciseness: float = Field(..., ge=0.0, le=100.0)

    model_config = ConfigDict(from_attributes=True)


class CompetencyDimensionTrend(BaseModel):
    """Longitudinal metrics and trend classification for a single competency dimension."""

    dimension: str = Field(..., description="Competency dimension name")
    latest_score: float = Field(..., ge=0.0, le=100.0, description="Most recent session score")
    average_score: float = Field(..., ge=0.0, le=100.0, description="Historical average score")
    best_score: float = Field(..., ge=0.0, le=100.0, description="All-time peak score")
    previous_score: float = Field(..., ge=0.0, le=100.0, description="Prior session score")
    score_change: float = Field(..., description="Delta from prior session")
    trend: TrendDirection = Field(..., description="Dimension trend classification")
    number_of_interviews: int = Field(..., ge=0, description="Number of evaluated data points")

    model_config = ConfigDict(from_attributes=True)


class CompetencyTrendResponse(BaseModel):
    """Complete 6-competency longitudinal metrics and chronological history."""

    dimensions: list[CompetencyDimensionTrend] = Field(default_factory=list)
    points: list[CompetencyTrendPoint] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class RoleAnalyticsItem(BaseModel):
    """Aggregated performance metrics segmented by target job role."""

    role: str = Field(..., description="Job role title")
    number_of_interviews: int = Field(..., ge=0, description="Completed interviews for this role")
    average_score: float = Field(..., ge=0.0, le=100.0, description="Mean overall score")
    best_score: float = Field(..., ge=0.0, le=100.0, description="Peak overall score")
    latest_score: float = Field(..., ge=0.0, le=100.0, description="Latest session score")
    average_readiness: float = Field(..., ge=0.0, le=100.0, description="Mean readiness score")
    strongest_competency: str = Field(..., description="Top competency for this role")
    weakest_competency: str = Field(..., description="Lowest competency for this role")

    model_config = ConfigDict(from_attributes=True)


class RecurringWeakness(BaseModel):
    """Systemic weakness pattern detected across multiple interview sessions."""

    weakness: str = Field(..., description="Normalized weakness category or topic")
    frequency: int = Field(..., ge=1, description="Occurrences count across evaluations")
    affected_interviews: int = Field(..., ge=1, description="Number of distinct interview sessions")
    severity: WeaknessSeverity = Field(..., description="Severity classification")
    latest_score: float = Field(..., ge=0.0, le=100.0, description="Recent competency score in this domain")
    recommended_focus: str = Field(..., description="Targeted remediation exercise")

    model_config = ConfigDict(from_attributes=True)


class BestInterview(BaseModel):
    """Peak performance interview session details."""

    interview_id: uuid.UUID = Field(..., description="Interview identifier")
    role: str = Field(..., description="Target job role")
    date: str = Field(..., description="Formatted completion date")
    overall_score: float = Field(..., ge=0.0, le=100.0, description="Peak overall score")
    readiness_score: float = Field(..., ge=0.0, le=100.0, description="Peak readiness score")
    strongest_competency: str = Field(..., description="Top performing dimension")

    model_config = ConfigDict(from_attributes=True)


class MostImprovedCompetency(BaseModel):
    """Competency demonstrating the highest net positive improvement."""

    competency: str = Field(..., description="Competency dimension name")
    baseline_score: float = Field(..., ge=0.0, le=100.0, description="First recorded score")
    latest_score: float = Field(..., ge=0.0, le=100.0, description="Most recent score")
    improvement_points: float = Field(..., description="Net point delta from baseline")
    number_of_interviews: int = Field(..., ge=0, description="Total contributing data points")

    model_config = ConfigDict(from_attributes=True)


class ReadinessProgression(BaseModel):
    """Longitudinal tracking of hiring bar readiness over time."""

    latest_readiness: float = Field(..., ge=0.0, le=100.0, description="Latest readiness score")
    average_readiness: float = Field(..., ge=0.0, le=100.0, description="Mean readiness score")
    best_readiness: float = Field(..., ge=0.0, le=100.0, description="Peak readiness score")
    readiness_trend: TrendDirection = Field(..., description="Readiness trajectory")
    readiness_change: float = Field(..., description="Readiness delta from prior session")

    model_config = ConfigDict(from_attributes=True)


class NextBestFocus(BaseModel):
    """Single highest-leverage skill priority for upcoming interview preparation."""

    competency: str = Field(..., description="Target competency dimension")
    reason: str = Field(..., description="Diagnostic justification grounded in multi-session evidence")
    recommended_focus: str = Field(..., description="Concrete actionable practice recommendation")

    model_config = ConfigDict(from_attributes=True)


class ProgressAnalyticsResponse(BaseModel):
    """Comprehensive performance dashboard payload consolidating all longitudinal analytics."""

    summary: PerformanceSummary = Field(..., description="Overall executive KPIs")
    score_trends: list[ScoreTrendPoint] = Field(default_factory=list, description="Chronological score series")
    competency_trends: CompetencyTrendResponse = Field(..., description="6-dimension trend metrics & series")
    recurring_weaknesses: list[RecurringWeakness] = Field(default_factory=list, description="Systemic gap patterns")
    role_analytics: list[RoleAnalyticsItem] = Field(default_factory=list, description="Role-segmented performance")
    best_interview: BestInterview | None = Field(None, description="All-time best interview session")
    most_improved_competency: MostImprovedCompetency | None = Field(
        None, description="Dimension with highest net gain"
    )
    readiness_progression: ReadinessProgression = Field(..., description="Hiring readiness trajectory")
    next_best_focus: NextBestFocus = Field(..., description="Recommended immediate practice milestone")

    model_config = ConfigDict(from_attributes=True)


class RecurringStrengthItem(BaseModel):
    """Demonstrated strength pattern observed across multiple completed interviews."""

    competency: str = Field(..., description="Competency name")
    evidence_count: int = Field(..., ge=1, description="Number of distinct supporting sessions")
    average_score: float = Field(..., ge=0.0, le=100.0, description="Average score across demonstrating sessions")
    supporting_evidence: list[str] = Field(default_factory=list, description="Explicit observations from evaluations")
    confidence: float = Field(default=0.90, ge=0.0, le=1.0, description="Confidence in strength stability")

    model_config = ConfigDict(from_attributes=True)


class HistoricalComparisonItem(BaseModel):
    """Direct comparison between latest performance and historical performance."""

    latest_score: float = Field(..., ge=0.0, le=100.0)
    previous_score: float | None = Field(default=None)
    historical_average: float = Field(..., ge=0.0, le=100.0)
    latest_vs_previous_delta: float | None = Field(default=None)
    latest_vs_average_delta: float = Field(...)
    is_improvement: bool = Field(...)
    summary: str = Field(...)

    model_config = ConfigDict(from_attributes=True)


class CohortBenchmarkResponse(BaseModel):
    """Privacy-safe, anonymized comparison against statistical peer cohorts."""

    status: BenchmarkStatus = Field(..., description="Availability status")
    fallback_level: CohortFallbackLevel = Field(default=CohortFallbackLevel.UNAVAILABLE)
    cohort_size: int = Field(default=0, ge=0, description="Number of completed interviews in comparison cohort")
    min_required_cohort_size: int = Field(default=30, description="Minimum cohort size required for statistical validity")
    percentile_rank: float | None = Field(default=None, ge=0.0, le=100.0, description="Candidate percentile in cohort")
    cohort_mean: float | None = Field(default=None, ge=0.0, le=100.0, description="Cohort mean score")
    cohort_median: float | None = Field(default=None, ge=0.0, le=100.0, description="Cohort median score")
    confidence: BenchmarkConfidence = Field(default=BenchmarkConfidence.UNAVAILABLE)
    comparison_label: str = Field(default="", description="Descriptive cohort definition (e.g. Senior Backend)")
    disclaimer: str = Field(
        default="Cohort comparisons are fully anonymized. Minimum 30 comparable sessions required.",
        description="Privacy and methodology disclaimer",
    )

    model_config = ConfigDict(from_attributes=True)


class LongitudinalProfile(BaseModel):
    """Canonical longitudinal candidate intelligence and cohort benchmark representation."""

    candidate_id: uuid.UUID = Field(..., description="Authenticated candidate user identifier")
    analysis_period: str = Field(..., description="Historical time window analyzed")
    completed_interviews: int = Field(..., ge=0, description="Total evaluated completed interviews")
    data_sufficiency: DataSufficiencyState = Field(..., description="Data sufficiency tier")
    data_sufficiency_message: str = Field(..., description="Candidate-facing guidance on trend reliability")
    overall_score_trend: TrendDirection = Field(..., description="Overall trajectory direction")
    competency_progression: list[CompetencyDimensionTrend] = Field(default_factory=list)
    skill_velocity: SkillVelocityRating = Field(..., description="Direction and rate of skill acquisition")
    skill_velocity_explanation: str = Field(..., description="Grounded explanation of skill velocity")
    readiness_trajectory: ReadinessProgression = Field(..., description="Hiring readiness trajectory")
    recurring_strengths: list[RecurringStrengthItem] = Field(default_factory=list)
    recurring_weaknesses: list[RecurringWeakness] = Field(default_factory=list)
    recent_changes: list[str] = Field(default_factory=list, description="Verified recent performance changes")
    historical_comparison: HistoricalComparisonItem | None = Field(default=None)
    benchmark: CohortBenchmarkResponse = Field(..., description="Anonymized cohort comparison")
    confidence: float = Field(default=0.85, ge=0.0, le=1.0, description="Evaluator longitudinal confidence")
    last_updated: datetime = Field(..., description="Timestamp of latest data aggregation")

    model_config = ConfigDict(from_attributes=True)
