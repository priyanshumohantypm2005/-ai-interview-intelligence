import uuid
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

from app.schemas.analytics import TrendDirection


class CalibrationState(str, Enum):
    """Truthful candidate calibration states based on completed interview count."""

    NO_DATA = "NO_DATA"           # 0 interviews
    BASELINE = "BASELINE"         # 1 interview: baseline established
    CALIBRATING = "CALIBRATING"   # 2 interviews: direct comparison
    CALIBRATED = "CALIBRATED"     # 3+ interviews: longitudinal intelligence


class CompetencyPriorityLevel(str, Enum):
    """Personalized priority level assigned to a competency dimension."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"
    UNRATED = "UNRATED"


class RolePerformanceItem(BaseModel):
    """Role-specific aggregated performance."""

    role: str = Field(..., description="Target job role")
    interview_count: int = Field(..., ge=0, description="Completed interviews for role")
    average_score: float = Field(..., ge=0.0, le=100.0, description="Average score in role")
    latest_score: float = Field(..., ge=0.0, le=100.0, description="Latest score in role")
    readiness_level: str = Field(..., description="Readiness tier for this role")


class PerformanceProfile(BaseModel):
    """Quantitative performance history derived strictly from completed interviews."""

    total_interviews: int = Field(..., ge=0, description="Total sessions created")
    completed_interviews: int = Field(..., ge=0, description="Completed evaluation sessions")
    baseline_score: float | None = Field(default=None, description="Score from first completed interview")
    latest_score: float | None = Field(default=None, description="Score from most recent completed interview")
    average_score: float | None = Field(default=None, description="Average overall score across completed sessions")
    score_delta: float | None = Field(default=None, description="Score change from baseline to latest session")
    score_trend: TrendDirection = Field(default=TrendDirection.INSUFFICIENT_DATA, description="Longitudinal trend direction")
    strongest_competency: str | None = Field(default=None, description="Current highest scoring competency")
    weakest_competency: str | None = Field(default=None, description="Current lowest scoring competency")
    consistency_score: float | None = Field(default=None, description="Score variance / consistency metric (0-100)")
    role_performance: list[RolePerformanceItem] = Field(default_factory=list, description="Role breakdown")


class CompetencyProfileItem(BaseModel):
    """Individual competency dimension profile with real data and calibration priority."""

    dimension: str = Field(..., description="Competency name")
    current_score: float | None = Field(default=None, description="Score in most recent session")
    historical_average: float | None = Field(default=None, description="Average score across completed sessions")
    trend: TrendDirection = Field(default=TrendDirection.INSUFFICIENT_DATA, description="Trend for this competency")
    priority_level: CompetencyPriorityLevel = Field(default=CompetencyPriorityLevel.UNRATED, description="Targeting priority")
    calibration_state: CalibrationState = Field(..., description="Calibration tier for this dimension")


class ReadinessProfile(BaseModel):
    """Personalized readiness assessment with blockers and direction."""

    current_readiness: float | None = Field(default=None, description="Readiness score (0-100)")
    readiness_level: str | None = Field(default=None, description="Readiness tier label")
    readiness_direction: TrendDirection = Field(default=TrendDirection.INSUFFICIENT_DATA, description="Readiness trajectory")
    top_blockers: list[str] = Field(default_factory=list, description="Primary verified risk factors")
    calibration_status: str = Field(..., description="Truthful calibration statement")


class LongitudinalInsights(BaseModel):
    """Deep patterns derived only when completed interviews >= 3."""

    persistent_weaknesses: list[str] = Field(default_factory=list, description="Weaknesses recurring in 2+ sessions")
    resolved_weaknesses: list[str] = Field(default_factory=list, description="Past gaps that improved significantly")
    fastest_improving_competency: str | None = Field(default=None, description="Dimension with largest positive delta")
    slowest_improving_competency: str | None = Field(default=None, description="Dimension with lowest progress")
    consistency_rating: str = Field(default="Calibrating", description="Performance stability assessment")
    key_patterns: list[str] = Field(default_factory=list, description="Verified longitudinal performance patterns")


class ResumeSkillItem(BaseModel):
    """Distinction between resume claim and verified interview performance."""

    skill: str = Field(..., description="Skill name")
    claimed_in_resume: bool = Field(default=True, description="Found in candidate uploaded resume")
    verified_in_interview: bool = Field(default=False, description="Demonstrated in evaluated mock interview")
    interview_score: float | None = Field(default=None, description="Verified performance score if tested")


class ResumeIntelligenceConnection(BaseModel):
    """Explicitly bridges resume intelligence while preventing unearned skill claims."""

    has_resume: bool = Field(default=False, description="Whether candidate has uploaded a resume")
    resume_id: uuid.UUID | None = Field(default=None, description="Associated resume id")
    target_role: str | None = Field(default=None, description="Target role from resume or profile")
    extracted_skills: list[str] = Field(default_factory=list, description="Skills parsed from resume")
    verified_skills: list[str] = Field(default_factory=list, description="Skills verified in interview performance")
    unverified_resume_skills: list[str] = Field(default_factory=list, description="Resume skills not yet demonstrated")
    skills_breakdown: list[ResumeSkillItem] = Field(default_factory=list, description="Detailed skill verification map")
    distinction_note: str = Field(
        default="Resume claims represent self-reported background; verified skills require interview performance demonstration.",
        description="Clarifying disclaimer",
    )


class CandidateIntelligenceProfile(BaseModel):
    """Comprehensive, reusable conceptual candidate profile derived from existing persisted data."""

    user_id: uuid.UUID = Field(..., description="Candidate user identifier")
    calibration_state: CalibrationState = Field(..., description="Calibration tier")
    calibration_message: str = Field(..., description="Candidate-facing calibration status message")
    performance_profile: PerformanceProfile = Field(..., description="Quantitative interview performance history")
    competency_profile: list[CompetencyProfileItem] = Field(default_factory=list, description="Dimensional breakdown")
    readiness_profile: ReadinessProfile = Field(..., description="Readiness telemetry and blockers")
    longitudinal_insights: LongitudinalInsights | None = Field(
        default=None, description="Patterns surfaced only for candidates with 3+ completed sessions"
    )
    resume_intelligence: ResumeIntelligenceConnection = Field(
        default_factory=ResumeIntelligenceConnection, description="Separated resume vs interview signals"
    )
    suggested_practice_priority: str | None = Field(
        default=None, description="Highest impact focus area based on verified gaps"
    )


class InterviewPlanResponse(BaseModel):
    """Personalized interview strategy generated before an interview session."""

    role: str = Field(..., description="Target role for planned session")
    target_difficulty: str = Field(..., description="Calibrated starting difficulty level")
    primary_focus_competency: str = Field(..., description="Top targeted competency gap")
    secondary_focus_competency: str | None = Field(default=None, description="Secondary focus area")
    planned_question_count: int = Field(default=4, description="Target question sequence length")
    candidate_rationale: str = Field(..., description="Concise candidate-facing explanation of interview plan")
    reinforcement_topics: list[str] = Field(default_factory=list, description="Topics targeted for gap reinforcement")
    excluded_previous_questions_count: int = Field(default=0, description="Past questions filtered out for diversity")


class CoachChatRequest(BaseModel):
    """Context-aware candidate coaching query."""

    message: str = Field(..., min_length=1, max_length=1000, description="Candidate coaching question")


class CoachChatResponse(BaseModel):
    """Personalized AI coach reply grounded strictly in candidate history."""

    reply: str = Field(..., description="Contextual coaching response")
    practice_topic: str = Field(..., description="Recommended practice drill topic")
    target_competency: str = Field(..., description="Competency targeted by drill")
    expected_impact: str = Field(..., description="Realistic improvement projection")
    calibration_note: str | None = Field(default=None, description="Calibration caveat if data is early")
