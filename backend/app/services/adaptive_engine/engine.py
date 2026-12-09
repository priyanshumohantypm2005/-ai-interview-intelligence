import logging
import uuid
from typing import Any, Sequence

from app.db.models.answer import Answer
from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.db.models.question import Question
from app.db.types import DifficultyLevel, InterviewMode
from app.schemas.evaluation import CompetencyScores
from app.services.adaptive_engine.models import (
    AdaptationAction,
    AdaptiveInterviewState,
    AdaptiveQuestionDecision,
)
from app.services.adaptive_engine.policy import (
    AdaptiveDifficultyPolicy,
    AdaptiveTerminationPolicy,
)
from app.services.adaptive_engine.selector import AdaptiveQuestionSelector

logger = logging.getLogger(__name__)


class AdaptiveInterviewEngine:
    """Orchestrates dynamic mock interview progression, difficulty calibration, and gap targeting."""

    def __init__(self, min_questions: int = 3, max_questions: int = 5) -> None:
        self.min_questions = min_questions
        self.max_questions = max_questions

    def build_state(
        self,
        interview: Interview,
        evaluations: Sequence[Evaluation] | None = None,
    ) -> AdaptiveInterviewState:
        """Construct current adaptive telemetry state from database entities."""
        answered_questions = [
            q for q in sorted(interview.questions, key=lambda x: x.order_index)
            if q.answer is not None
        ]
        answered_topics = [q.topic for q in answered_questions]
        answered_ids = [q.id.hex for q in answered_questions]

        # Extract recent scores
        recent_scores: list[float] = []
        last_weaknesses: list[str] = []
        last_missing: list[str] = []

        if evaluations:
            for ev in evaluations:
                recent_scores.append(float(ev.final_weighted_score))
                if ev.weaknesses:
                    last_weaknesses.extend(ev.weaknesses)
                if ev.missing_points:
                    last_missing.extend(ev.missing_points)

        # Calculate dimensional competencies
        competencies = self._calculate_competencies(evaluations or [])
        comp_dict = competencies.model_dump()
        weakest_comp = min(comp_dict.items(), key=lambda x: x[1])[0].replace("_", " ").title()
        strongest_comp = max(comp_dict.items(), key=lambda x: x[1])[0].replace("_", " ").title()

        current_diff = interview.difficulty_level

        return AdaptiveInterviewState(
            interview_id=interview.id,
            role=interview.title,
            interview_mode=interview.interview_mode,
            current_difficulty=current_diff,
            target_difficulty=current_diff,
            questions_answered_count=len(answered_questions),
            min_questions=self.min_questions,
            max_questions=self.max_questions,
            answered_question_ids=answered_ids,
            answered_topics=answered_topics,
            recent_scores=recent_scores,
            competency_scores=competencies,
            weakest_competency=weakest_comp,
            strongest_competency=strongest_comp,
            last_weaknesses=last_weaknesses,
            last_missing_points=last_missing,
        )

    def select_initial_question(
        self,
        interview: Interview,
        historical_answered_ids: set[str] | list[str] | None = None,
    ) -> AdaptiveQuestionDecision:
        """Select initial baseline question for a new session with cross-session anti-repetition."""
        state = self.build_state(interview, evaluations=[])
        return AdaptiveQuestionSelector.select_next_question(
            state=state,
            action=AdaptationAction.START,
            difficulty=interview.difficulty_level,
            reason=f"Initial baseline question selected for {interview.title} ({interview.difficulty_level.value.upper()}).",
            historical_answered_ids=historical_answered_ids,
        )

    def decide_next_step(
        self,
        interview: Interview,
        evaluations: Sequence[Evaluation],
        historical_answered_ids: set[str] | list[str] | None = None,
    ) -> AdaptiveQuestionDecision:
        """Evaluate recent telemetry and determine next adaptive question or completion."""
        state = self.build_state(interview, evaluations)

        # 1. Termination Check
        should_term, term_reason = AdaptiveTerminationPolicy.should_terminate(state)
        if should_term:
            return AdaptiveQuestionDecision(
                question_id="complete",
                topic="Conclusion",
                category="Evaluation",
                difficulty=state.current_difficulty,
                question_text="",
                context_notes="",
                ideal_answer_rubric="",
                target_competency=state.strongest_competency,
                action=AdaptationAction.COMPLETE,
                reason=term_reason,
                should_complete=True,
            )

        # 2. Difficulty Calibration
        latest_score = state.recent_scores[-1] if state.recent_scores else 75.0
        next_diff, action, diff_reason = AdaptiveDifficultyPolicy.evaluate_difficulty(state, latest_score)
        state.target_difficulty = next_diff

        # 3. Check for Follow-Up Deepen vs Weakness Targeting
        if latest_score < 70.0 and state.last_missing_points:
            action = AdaptationAction.TARGET_WEAKNESS
            reason = f"{diff_reason} Target gap identified in {state.weakest_competency}."
        elif latest_score >= 85.0:
            action = AdaptationAction.ESCALATE_DIFFICULTY
            reason = f"{diff_reason} Advancing to deeper architectural tradeoffs."
        else:
            action = AdaptationAction.CONTINUE
            reason = diff_reason

        # 4. Select Next Question
        decision = AdaptiveQuestionSelector.select_next_question(
            state=state,
            action=action,
            difficulty=next_diff,
            reason=reason,
            historical_answered_ids=historical_answered_ids,
        )
        return decision

    async def decide_next_step_async(
        self,
        interview: Interview,
        evaluations: Sequence[Evaluation],
        ai_client: Any = None,
        historical_answered_ids: set[str] | list[str] | None = None,
    ) -> AdaptiveQuestionDecision:
        """Asynchronously decide next step with optional LLM follow-up generation and robust fallback."""
        decision = self.decide_next_step(interview, evaluations, historical_answered_ids=historical_answered_ids)
        if decision.should_complete or not ai_client or not ai_client.has_active_provider():
            return decision

        try:
            import uuid
            from app.services.ai.models import LLMAdaptiveFollowUpOutput
            from app.services.ai.prompts.adaptive import build_adaptive_follow_up_prompt

            last_eval = evaluations[-1] if evaluations else None
            last_q_text = last_eval.question.question_text if last_eval and hasattr(last_eval, "question") and last_eval.question else "Previous Architecture Question"
            last_ans = last_eval.question.answer.candidate_answer if last_eval and hasattr(last_eval, "question") and last_eval.question and last_eval.question.answer else "N/A"
            feedback_txt = last_eval.feedback_summary if last_eval else "Standard progression"

            diff_str = getattr(decision.difficulty, "value", str(decision.difficulty))
            sys_prompt, user_prompt = build_adaptive_follow_up_prompt(
                role=interview.title,
                previous_question=last_q_text,
                previous_answer=last_ans,
                target_competency=decision.target_competency,
                target_difficulty=diff_str,
                evaluation_feedback=feedback_txt,
            )

            gen_obj, metrics = await ai_client.generate_structured_output(
                system_instruction=sys_prompt,
                user_prompt=user_prompt,
                schema_cls=LLMAdaptiveFollowUpOutput,
                operation_name="adaptive_follow_up_generation",
            )

            if gen_obj.question_text and len(gen_obj.question_text) >= 15:
                return AdaptiveQuestionDecision(
                    question_id=f"llm-gen-{uuid.uuid4().hex[:8]}",
                    topic=gen_obj.topic,
                    category=gen_obj.category,
                    difficulty=DifficultyLevel(gen_obj.difficulty),
                    question_text=gen_obj.question_text,
                    context_notes=gen_obj.context_notes or decision.context_notes,
                    ideal_answer_rubric=gen_obj.ideal_answer_rubric,
                    target_competency=gen_obj.target_competency or decision.target_competency,
                    action=decision.action,
                    reason=f"{decision.reason} (Adaptive AI follow-up calibrated for {gen_obj.topic}).",
                )
        except Exception as e:
            logger.debug("Adaptive LLM follow-up generation skipped (%s); using verified question bank.", e)

        return decision


    def _calculate_competencies(self, evaluations: Sequence[Evaluation]) -> CompetencyScores:
        """Aggregate 6 platform competency dimensions from evaluated questions."""
        if not evaluations:
            return CompetencyScores(
                technical_depth=75.0,
                problem_solving=75.0,
                confidence_presence=75.0,
                clarity_structure=75.0,
                behavioral_leadership=75.0,
                communication_conciseness=75.0,
            )

        avg_correctness = sum(e.correctness_score for e in evaluations) / len(evaluations)
        avg_depth = sum(e.depth_score for e in evaluations) / len(evaluations)
        avg_relevance = sum(e.relevance_score for e in evaluations) / len(evaluations)
        avg_ps = sum(e.problem_solving_score for e in evaluations) / len(evaluations)
        avg_comm = sum(e.communication_score for e in evaluations) / len(evaluations)

        tech_depth = round(0.60 * avg_depth + 0.40 * avg_correctness, 1)
        prob_solving = round(0.65 * avg_ps + 0.35 * avg_correctness, 1)
        conf_presence = round(0.55 * avg_comm + 0.45 * avg_depth, 1)
        clarity_struct = round(0.60 * avg_relevance + 0.40 * avg_comm, 1)
        behav_lead = round(0.50 * avg_ps + 0.50 * avg_comm, 1)
        comm_concise = round(0.70 * avg_comm + 0.30 * avg_relevance, 1)

        return CompetencyScores(
            technical_depth=min(max(tech_depth, 0.0), 100.0),
            problem_solving=min(max(prob_solving, 0.0), 100.0),
            confidence_presence=min(max(conf_presence, 0.0), 100.0),
            clarity_structure=min(max(clarity_struct, 0.0), 100.0),
            behavioral_leadership=min(max(behav_lead, 0.0), 100.0),
            communication_conciseness=min(max(comm_concise, 0.0), 100.0),
        )
