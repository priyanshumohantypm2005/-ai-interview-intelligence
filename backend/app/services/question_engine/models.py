from dataclasses import dataclass, field
from typing import Any

from app.db.types import DifficultyLevel, InterviewMode


@dataclass
class QuestionSeedData:
    """Encapsulates a fully configured question blueprint ready for database persistence."""

    order_index: int
    category: str
    topic: str
    difficulty: str
    question_text: str
    context_notes: str | None
    ideal_answer_rubric: str
    competency_dimensions: list[str] = field(default_factory=list)
    expected_answer_structure: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class QuestionBlueprintStep:
    """Defines structural criteria for a specific position in an interview."""

    order_index: int
    category_focus: str
    competency_focus: str
    difficulty_target: DifficultyLevel
    description: str
