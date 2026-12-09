import uuid
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RecommendationPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RecommendationCategory(str, Enum):
    TECHNICAL = "technical"
    PROBLEM_SOLVING = "problem_solving"
    COMMUNICATION = "communication"
    BEHAVIORAL = "behavioral"
    LEADERSHIP = "leadership"
    INTERVIEW_STRATEGY = "interview_strategy"


class GapLevel(str, Enum):
    EXCELLENT = "EXCELLENT"
    STRONG = "STRONG"
    DEVELOPING = "DEVELOPING"
    NEEDS_IMPROVEMENT = "NEEDS_IMPROVEMENT"
    CRITICAL_GAP = "CRITICAL_GAP"


class ReadinessLevel(str, Enum):
    INTERVIEW_READY = "INTERVIEW_READY"
    STRONG_CANDIDATE = "STRONG_CANDIDATE"
    NEARLY_READY = "NEARLY_READY"
    NEEDS_MORE_PRACTICE = "NEEDS_MORE_PRACTICE"
    NOT_READY = "NOT_READY"


class CompetencyGapResponse(BaseModel):
    """Detailed evaluation gap classification for a single competency dimension."""

    dimension: str = Field(..., description="Name of the competency dimension")
    score: float = Field(..., ge=0.0, le=100.0, description="Achieved score (0-100)")
    level: GapLevel = Field(..., description="Categorical competency tier")
    priority: RecommendationPriority = Field(..., description="Action prioritization level")
    explanation: str = Field(..., description="Diagnostic rationale for the gap assessment")
    recommended_action: str = Field(..., description="High-impact remediation guidance")

    model_config = ConfigDict(from_attributes=True)


class RecommendationItemResponse(BaseModel):
    """Specific personalized recommendation with target goals and practice budget."""

    id: str = Field(..., description="Unique recommendation identifier")
    category: str = Field(..., description="Domain focus category")
    priority: RecommendationPriority = Field(..., description="Priority severity")
    title: str = Field(..., description="Concise recommendation title")
    reason: str = Field(..., description="Why this gap matters for candidate's target role")
    current_score: float = Field(..., ge=0.0, le=100.0, description="Baseline score")
    target_score: float = Field(..., ge=0.0, le=100.0, description="Target benchmark score")
    gap: float = Field(..., description="Point deficit to target benchmark")
    action: str = Field(..., description="Concrete exercise or study technique")
    expected_impact: str = Field(..., description="Anticipated score / delivery improvement")
    practice_time_minutes: int = Field(..., ge=0, description="Suggested practice duration")

    model_config = ConfigDict(from_attributes=True)


class ActionPlanItem(BaseModel):
    """Structured step within the candidate's personalized study and drill plan."""

    title: str = Field(..., description="Action item title")
    description: str = Field(..., description="Detailed instructions")
    category: str = Field(..., description="Focus skill category")
    priority: RecommendationPriority = Field(..., description="Urgency level")
    estimated_minutes: int = Field(..., ge=0, description="Estimated completion time")
    measurable_goal: str = Field(..., description="Quantifiable target milestone")

    model_config = ConfigDict(from_attributes=True)


class PracticeQuestionRecommendation(BaseModel):
    """Targeted practice question suggested from the question bank to close verified gaps."""

    question_id: str = Field(..., description="Question bank identifier")
    topic: str = Field(..., description="Core architectural or behavioral topic")
    category: str = Field(..., description="Question domain category")
    difficulty: str = Field(..., description="Difficulty level (easy, medium, hard)")
    reason: str = Field(..., description="Why this specific question was recommended")
    target_competency: str = Field(..., description="Primary competency exercised")

    model_config = ConfigDict(from_attributes=True)


class ReadinessResponse(BaseModel):
    """Interview readiness evaluation based on aggregate performance and critical gaps."""

    interview_id: uuid.UUID = Field(..., description="Interview session identifier")
    readiness_score: float = Field(..., ge=0.0, le=100.0, description="Readiness score (0-100)")
    readiness_level: ReadinessLevel = Field(..., description="Readiness category tier")
    biggest_risk: str = Field(..., description="Primary failure mode or risk factor")
    strongest_area: dict[str, Any] = Field(..., description="Highest-scoring competency area")
    next_best_action: str = Field(..., description="Single highest-leverage immediate step")

    model_config = ConfigDict(from_attributes=True)


class InterviewRecommendationResponse(BaseModel):
    """Comprehensive personalized coaching report with gaps, action plan, and targeted questions."""

    interview_id: uuid.UUID = Field(..., description="Interview session identifier")
    overall_score: float = Field(..., ge=0.0, le=100.0, description="Overall interview score")
    readiness_score: float = Field(..., ge=0.0, le=100.0, description="Interview readiness score")
    readiness_level: ReadinessLevel = Field(..., description="Readiness tier")
    strongest_area: dict[str, Any] = Field(..., description="Top performing dimension")
    biggest_gap: dict[str, Any] = Field(..., description="Primary improvement opportunity")
    competency_gaps: list[CompetencyGapResponse] = Field(
        default_factory=list, description="Dimensional gap analysis"
    )
    recommendations: list[RecommendationItemResponse] = Field(
        default_factory=list, description="Prioritized recommendations"
    )
    action_plan: list[ActionPlanItem] = Field(
        default_factory=list, description="Measurable action steps"
    )
    practice_questions: list[PracticeQuestionRecommendation] = Field(
        default_factory=list, description="Curated targeted practice questions"
    )
    coaching_summary: str = Field(..., description="Holistic executive coaching summary")
    next_best_action: str = Field(..., description="Immediate next milestone recommendation")

    model_config = ConfigDict(from_attributes=True)
