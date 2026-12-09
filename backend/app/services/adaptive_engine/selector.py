from app.db.types import DifficultyLevel
from app.services.adaptive_engine.models import AdaptationAction, AdaptiveInterviewState, AdaptiveQuestionDecision
from app.services.question_engine.bank import QUESTION_BANK


class AdaptiveQuestionSelector:
    """Selects next-best interview questions targeting candidate gaps and difficulty."""

    @classmethod
    def select_next_question(
        cls,
        state: AdaptiveInterviewState,
        action: AdaptationAction,
        difficulty: DifficultyLevel,
        reason: str,
        historical_answered_ids: set[str] | list[str] | None = None,
    ) -> AdaptiveQuestionDecision:
        """Select next optimal question from QUESTION_BANK matching adaptive criteria."""
        role_lower = state.role.lower()

        # 1. Filter questions by role domain/keywords
        domain_pool = [
            q for q in QUESTION_BANK
            if any(kw in role_lower for kw in q.get("role_keywords", []))
        ]
        if not domain_pool:
            domain_pool = QUESTION_BANK

        # 2. Exclude already answered question IDs (session + past history) and topics
        session_excluded_ids = set(state.answered_question_ids)
        all_excluded_ids = set(session_excluded_ids)
        if historical_answered_ids:
            all_excluded_ids.update(historical_answered_ids)

        unasked_pool = [
            q for q in domain_pool
            if q["id"] not in all_excluded_ids
            and q.get("topic") not in state.answered_topics
        ]
        if not unasked_pool and historical_answered_ids:
            # If past-session filter exhausted available questions, fallback to unasked in current session
            unasked_pool = [
                q for q in domain_pool
                if q["id"] not in session_excluded_ids
                and q.get("topic") not in state.answered_topics
            ]
        if not unasked_pool:
            # If domain pool exhausted, allow any unasked question from entire bank
            unasked_pool = [
                q for q in QUESTION_BANK
                if q["id"] not in session_excluded_ids
            ]
        if not unasked_pool:
            # If completely exhausted, reuse lowest frequency question
            unasked_pool = domain_pool or QUESTION_BANK

        # 3. Check for Follow-Up / Deepen candidate
        if action == AdaptationAction.FOLLOW_UP_DEEPEN and state.answered_topics:
            last_topic = state.answered_topics[-1]
            follow_ups = [
                q for q in unasked_pool
                if q.get("difficulty") == difficulty.value
                and any(w in q.get("topic", "").lower() for w in last_topic.lower().split()[:2])
            ]
            if follow_ups:
                chosen = follow_ups[0]
                target_comp = chosen.get("competency_dimensions", ["Technical Depth"])[0]
                return AdaptiveQuestionDecision(
                    question_id=chosen["id"],
                    topic=chosen["topic"],
                    category=chosen["category"],
                    difficulty=DifficultyLevel(chosen["difficulty"]),
                    question_text=chosen["question_text"],
                    context_notes=chosen.get("context_notes", ""),
                    ideal_answer_rubric=chosen["ideal_answer_rubric"],
                    target_competency=target_comp,
                    action=AdaptationAction.FOLLOW_UP_DEEPEN,
                    reason=f"Follow-up challenge selected on '{chosen['topic']}' to evaluate architectural depth.",
                )

        # 4. Target candidate's weakest competency
        weakest_comp = state.weakest_competency or "Technical Depth"
        comp_matched_pool = [
            q for q in unasked_pool
            if weakest_comp in q.get("competency_dimensions", [])
        ]
        active_pool = comp_matched_pool if comp_matched_pool else unasked_pool

        # 5. Filter by difficulty
        diff_matched = [
            q for q in active_pool
            if q.get("difficulty") == difficulty.value
        ]
        if diff_matched:
            chosen = diff_matched[0]
        elif active_pool:
            chosen = active_pool[0]
        else:
            chosen = unasked_pool[0]

        target_comp = chosen.get("competency_dimensions", [weakest_comp])[0]
        chosen_diff = DifficultyLevel(chosen["difficulty"])

        return AdaptiveQuestionDecision(
            question_id=chosen["id"],
            topic=chosen["topic"],
            category=chosen["category"],
            difficulty=chosen_diff,
            question_text=chosen["question_text"],
            context_notes=chosen.get("context_notes", ""),
            ideal_answer_rubric=chosen["ideal_answer_rubric"],
            target_competency=target_comp,
            action=action,
            reason=reason,
        )
