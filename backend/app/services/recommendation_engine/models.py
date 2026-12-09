import uuid
from dataclasses import dataclass, field
from typing import Any

from app.schemas.recommendation import (
    ActionPlanItem,
    CompetencyGapResponse,
    GapLevel,
    PracticeQuestionRecommendation,
    ReadinessLevel,
    RecommendationItemResponse,
)


@dataclass
class CoachingRecommendationResult:
    """Internal model encapsulating generated recommendations, gap analysis, and readiness evaluation."""

    interview_id: uuid.UUID
    overall_score: float
    readiness_score: float
    readiness_level: ReadinessLevel
    strongest_area: dict[str, Any]
    biggest_gap: dict[str, Any]
    competency_gaps: list[CompetencyGapResponse] = field(default_factory=list)
    recommendations: list[RecommendationItemResponse] = field(default_factory=list)
    action_plan: list[ActionPlanItem] = field(default_factory=list)
    practice_questions: list[PracticeQuestionRecommendation] = field(default_factory=list)
    coaching_summary: str = ""
    next_best_action: str = ""

    def __post_init__(self) -> None:
        """Clamp scores between 0.0 and 100.0."""
        self.overall_score = max(0.0, min(100.0, float(self.overall_score)))
        self.readiness_score = max(0.0, min(100.0, float(self.readiness_score)))
