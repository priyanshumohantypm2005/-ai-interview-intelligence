from app.db.types import DifficultyLevel
from app.services.adaptive_engine.models import AdaptationAction, AdaptiveInterviewState


class AdaptiveDifficultyPolicy:
    """Deterministic policy for dynamic interview difficulty adjustment."""

    STRONG_THRESHOLD: float = 85.0
    WEAK_THRESHOLD: float = 65.0

    @classmethod
    def evaluate_difficulty(
        cls,
        state: AdaptiveInterviewState,
        latest_score: float,
    ) -> tuple[DifficultyLevel, AdaptationAction, str]:
        """Compute the next target difficulty based on candidate answer score."""
        current = state.current_difficulty

        if latest_score >= cls.STRONG_THRESHOLD:
            state.consecutive_strong += 1
            state.consecutive_weak = 0

            if current == DifficultyLevel.EASY:
                new_diff = DifficultyLevel.MEDIUM
                reason = f"Strong answer score ({latest_score:.1f}%) demonstrated core mastery. Escalating difficulty to MEDIUM."
                action = AdaptationAction.ESCALATE_DIFFICULTY
            elif current == DifficultyLevel.MEDIUM:
                new_diff = DifficultyLevel.HARD
                reason = f"Excellent answer score ({latest_score:.1f}%) demonstrated advanced problem solving. Escalating difficulty to HARD."
                action = AdaptationAction.ESCALATE_DIFFICULTY
            else:
                new_diff = DifficultyLevel.HARD
                reason = f"Consistent high performance ({latest_score:.1f}%). Maintaining peak HARD difficulty with deeper edge-case challenges."
                action = AdaptationAction.CONTINUE

            return new_diff, action, reason

        elif latest_score <= cls.WEAK_THRESHOLD:
            state.consecutive_weak += 1
            state.consecutive_strong = 0

            if current == DifficultyLevel.HARD:
                new_diff = DifficultyLevel.MEDIUM
                reason = f"Answer score ({latest_score:.1f}%) indicated gaps under high complexity. Calibrating difficulty down to MEDIUM."
                action = AdaptationAction.REDUCE_DIFFICULTY
            elif current == DifficultyLevel.MEDIUM:
                new_diff = DifficultyLevel.EASY
                reason = f"Answer score ({latest_score:.1f}%) indicated foundational gaps. Adjusting difficulty to EASY to test core fundamentals."
                action = AdaptationAction.REDUCE_DIFFICULTY
            else:
                new_diff = DifficultyLevel.EASY
                reason = f"Answer score ({latest_score:.1f}%). Maintaining EASY difficulty to reinforce foundational concepts."
                action = AdaptationAction.TARGET_WEAKNESS

            return new_diff, action, reason

        else:
            state.consecutive_strong = 0
            state.consecutive_weak = 0
            reason = f"Solid answer score ({latest_score:.1f}%). Maintaining {current.value.upper()} difficulty and broadening competency coverage."
            return current, AdaptationAction.CONTINUE, reason

    @classmethod
    def get_candidate_explanation(
        cls,
        action: AdaptationAction,
        difficulty: DifficultyLevel,
    ) -> str:
        """Produce natural, candidate-facing adaptation rationale free of internal engineering formulas."""
        if action == AdaptationAction.ESCALATE_DIFFICULTY:
            return "Let's explore a slightly deeper version of this topic."
        elif action == AdaptationAction.REDUCE_DIFFICULTY:
            return "Let's reinforce core foundations with a focused scenario."
        elif action == AdaptationAction.TARGET_WEAKNESS:
            return "Let's focus on this specific area to reinforce key concepts."
        elif action == AdaptationAction.FOLLOW_UP_DEEPEN:
            return "Let's dig deeper into the trade-offs you mentioned."
        return "Let's continue by exploring a related technical scenario."


class AdaptiveTerminationPolicy:
    """Deterministic policy for interview completion criteria."""

    @classmethod
    def should_terminate(
        cls,
        state: AdaptiveInterviewState,
    ) -> tuple[bool, str]:
        """Determine if the interview session has sufficient evidence to conclude."""
        count = state.questions_answered_count

        if count < state.min_questions:
            return False, f"Interview in progress ({count}/{state.min_questions} minimum required questions answered)."

        if count >= state.max_questions:
            return True, f"Maximum question budget reached ({count}/{state.max_questions} questions answered). Concluding interview."

        # If min questions answered and consecutive stable high performance
        if count >= state.min_questions and state.consecutive_strong >= 2:
            return True, f"Comprehensive competency signals gathered with verified mastery across {count} questions."

        return False, f"Continuing adaptive evaluation ({count}/{state.max_questions} questions completed)."
