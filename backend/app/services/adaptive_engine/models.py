import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from app.db.types import DifficultyLevel, InterviewMode
from app.schemas.evaluation import CompetencyScores


class AdaptationAction(str, Enum):
    """Action selected by the adaptive interview engine."""

    START = "START"
    CONTINUE = "CONTINUE"
    ESCALATE_DIFFICULTY = "ESCALATE_DIFFICULTY"
    REDUCE_DIFFICULTY = "REDUCE_DIFFICULTY"
    TARGET_WEAKNESS = "TARGET_WEAKNESS"
    FOLLOW_UP_DEEPEN = "FOLLOW_UP_DEEPEN"
    SWITCH_COMPETENCY = "SWITCH_COMPETENCY"
    COMPLETE = "COMPLETE"


@dataclass
class AdaptiveInterviewState:
    """Internal runtime state of an adaptive mock interview session."""

    interview_id: uuid.UUID
    role: str
    interview_mode: InterviewMode
    current_difficulty: DifficultyLevel
    target_difficulty: DifficultyLevel
    questions_answered_count: int = 0
    min_questions: int = 3
    max_questions: int = 5
    answered_question_ids: list[str] = field(default_factory=list)
    answered_topics: list[str] = field(default_factory=list)
    recent_scores: list[float] = field(default_factory=list)
    competency_scores: CompetencyScores | None = None
    weakest_competency: str = "Technical Depth"
    strongest_competency: str = "Technical Depth"
    consecutive_strong: int = 0
    consecutive_weak: int = 0
    last_weaknesses: list[str] = field(default_factory=list)
    last_missing_points: list[str] = field(default_factory=list)
    adaptation_reason: str = "Initial baseline question selected for role."
    last_action: AdaptationAction = AdaptationAction.START


@dataclass
class AdaptiveQuestionDecision:
    """Deterministic next-question decision produced by the adaptive interview engine."""

    question_id: str
    topic: str
    category: str
    difficulty: DifficultyLevel
    question_text: str
    context_notes: str
    ideal_answer_rubric: str
    target_competency: str
    action: AdaptationAction
    reason: str
    should_complete: bool = False
