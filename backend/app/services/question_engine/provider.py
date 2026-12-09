import abc
from typing import Sequence

from app.db.types import DifficultyLevel, InterviewMode
from app.services.question_engine.bank import QUESTION_BANK
from app.services.question_engine.models import QuestionSeedData


class BaseQuestionProvider(abc.ABC):
    """Abstract interface for provisioning structured interview questions."""

    @abc.abstractmethod
    async def generate_questions(
        self,
        role: str,
        mode: InterviewMode,
        difficulty: DifficultyLevel,
        count: int = 3,
    ) -> list[QuestionSeedData]:
        """Produce an ordered list of tailored interview questions based on session criteria."""
        raise NotImplementedError


class BankQuestionProvider(BaseQuestionProvider):
    """Deterministic, role-aware and difficulty-calibrated question bank provider."""

    def __init__(self, questions: Sequence[dict] | None = None) -> None:
        self._questions = list(questions if questions is not None else QUESTION_BANK)

    async def generate_questions(
        self,
        role: str,
        mode: InterviewMode,
        difficulty: DifficultyLevel,
        count: int = 3,
    ) -> list[QuestionSeedData]:
        """Select and sequence tailored questions matching candidate role and difficulty tier."""
        role_lower = role.lower()
        target_diff = difficulty.value.lower()

        # Score questions by role relevance
        scored_questions: list[tuple[int, dict]] = []
        for q in self._questions:
            score = 0
            # Check role keywords
            keywords = q.get("role_keywords", [])
            for kw in keywords:
                if kw in role_lower:
                    score += 10

            # Difficulty weighting
            q_diff = q.get("difficulty", "medium").lower()
            if target_diff == "adaptive":
                # Adaptive allows a spectrum of easy -> medium -> hard
                score += 5
            elif q_diff == target_diff:
                score += 8
            elif (target_diff == "hard" and q_diff == "medium") or (target_diff == "easy" and q_diff == "medium"):
                score += 3

            # Mode alignment
            if mode == InterviewMode.CODING and ("Algorithm" in q["category"] or "Data" in q["category"]):
                score += 5
            elif mode == InterviewMode.VOICE and ("Behavioral" in q["category"] or "Leadership" in q["category"]):
                score += 3

            scored_questions.append((score, q))

        # Sort highest score first
        scored_questions.sort(key=lambda x: x[0], reverse=True)

        selected_items: list[dict] = []
        used_categories: set[str] = set()

        # Step 1: Greedy selection prioritizing distinct categories
        for _, q in scored_questions:
            if len(selected_items) >= count:
                break
            cat = q["category"]
            if cat not in used_categories or len(selected_items) + (len(scored_questions) - len(selected_items)) <= count:
                selected_items.append(q)
                used_categories.add(cat)

        # Step 2: If we still need questions, fill remaining slots
        if len(selected_items) < count:
            for _, q in scored_questions:
                if q not in selected_items:
                    selected_items.append(q)
                if len(selected_items) >= count:
                    break

        # Step 3: Sequence into a balanced blueprint:
        # Technical/System Design first -> Applied -> Behavioral/Incident Leadership last
        def sequence_priority(item: dict) -> int:
            cat = item.get("category", "").lower()
            if "behavioral" in cat or "leadership" in cat or "people" in cat:
                return 3
            if "system" in cat or "architecture" in cat or "modeling" in cat:
                return 1
            return 2

        selected_items.sort(key=sequence_priority)

        # Format into QuestionSeedData with clean order_index (1-based)
        seed_data_list: list[QuestionSeedData] = []
        for idx, item in enumerate(selected_items[:count], start=1):
            seed_data_list.append(
                QuestionSeedData(
                    order_index=idx,
                    category=item["category"],
                    topic=item["topic"],
                    difficulty=item["difficulty"],
                    question_text=item["question_text"],
                    context_notes=item.get("context_notes"),
                    ideal_answer_rubric=item["ideal_answer_rubric"],
                    competency_dimensions=item.get("competency_dimensions", []),
                    expected_answer_structure=item.get("expected_answer_structure"),
                )
            )

        return seed_data_list
