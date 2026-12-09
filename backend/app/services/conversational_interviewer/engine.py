"""Core Conversational Interviewer Engine orchestrating realistic interview flow and decisions."""

import logging
from typing import Any, Sequence

from app.schemas.conversational import (
    FollowUpAction,
    InterviewerDecisionOutput,
    LLMInterviewerDecisionOutput,
)
from app.services.ai.client import AIClient
from app.services.conversational_interviewer.fallback import DeterministicConversationalFallback
from app.services.conversational_interviewer.prompts import build_interviewer_follow_up_prompt

logger = logging.getLogger("ai_interview_intelligence.conversational_interviewer")


class ConversationalInterviewerEngine:
    """Orchestrates natural, professional interviewer interactions, conversational framing, and follow-ups."""

    def __init__(self, ai_client: AIClient | None = None) -> None:
        self.ai_client = ai_client or AIClient()

    def generate_opening(
        self,
        role: str,
        difficulty: str = "medium",
        interview_mode: str = "text",
    ) -> str:
        """Generate a realistic, professional interviewer opening briefing."""
        mode_hint = (
            "You can respond using your microphone or the structured answer input."
            if interview_mode.lower() == "voice"
            else "Take your time to structure your thoughts and submit your response when ready."
        )
        return (
            f"Welcome. Today's session will focus on {role} competencies at the {difficulty.upper()} tier. "
            "I'll guide you through a sequence of technical and architectural problems, and may follow up "
            f"on specific trade-offs based on your answers. {mode_hint} When you're ready, let's begin."
        )

    def generate_question_delivery(
        self,
        question_text: str,
        category: str,
        question_number: int,
        total_questions: int,
        previous_category: str | None = None,
    ) -> tuple[str, str | None]:
        """Contextualize question delivery with smooth, natural domain transitions."""
        transition_phrase: str | None = None

        if previous_category and previous_category.lower() != category.lower():
            # Domain transition bridging
            p_cat = previous_category.strip()
            c_cat = category.strip()
            if "system" in p_cat.lower() and "behavioral" in c_cat.lower():
                transition_phrase = "Let's shift from technical architecture to how you lead and communicate technical decisions."
            elif "behavioral" in p_cat.lower() and "system" in c_cat.lower():
                transition_phrase = "Moving back to engineering foundations, let's explore distributed system trade-offs."
            elif "algorithm" in p_cat.lower() or "coding" in p_cat.lower():
                transition_phrase = f"That covers the algorithmic implementation. Now let's examine {c_cat}."
            else:
                transition_phrase = f"Let's transition from {p_cat} into {c_cat}."

        if question_number == 1:
            delivery = f"Let's start with a foundational problem in {category}.\n\n{question_text}"
        elif transition_phrase:
            delivery = f"{transition_phrase}\n\n{question_text}"
        elif question_number == total_questions:
            delivery = f"For our final problem today, let's look at {category}.\n\n{question_text}"
        else:
            delivery = f"Let's move into our next topic in {category}.\n\n{question_text}"

        return delivery, transition_phrase

    def generate_completion_utterance(
        self,
        completed_count: int,
        overall_score: float | None = None,
    ) -> str:
        """Generate a professional, encouraging closing wrap-up without disclosing internal formulas."""
        return (
            "Thank you for working through those problems. That concludes our interview today. "
            "I'm compiling your multi-dimensional diagnostic report now with your performance breakdown "
            "and targeted practice recommendations."
        )

    async def decide_follow_up_or_transition(
        self,
        role: str,
        parent_question_text: str,
        target_competency: str,
        ideal_rubric: str,
        candidate_answer: str,
        score: float = 75.0,
        missing_points: Sequence[str] | None = None,
        evaluation_feedback: str | None = None,
        already_followed_up: bool = False,
        is_near_completion: bool = False,
    ) -> InterviewerDecisionOutput:
        """Decide whether to probe deeper with a contextual follow-up or advance to the next planned question."""
        # 1. Pacing and Budget Guardrails
        if already_followed_up or is_near_completion:
            return DeterministicConversationalFallback.decide(
                role=role,
                parent_question_text=parent_question_text,
                target_competency=target_competency,
                candidate_answer=candidate_answer,
                score=score,
                missing_points=missing_points,
                already_followed_up=already_followed_up,
                is_near_completion=is_near_completion,
            )

        # 2. Check if AI client has an active provider
        if not self.ai_client or not self.ai_client.has_active_provider():
            return DeterministicConversationalFallback.decide(
                role=role,
                parent_question_text=parent_question_text,
                target_competency=target_competency,
                candidate_answer=candidate_answer,
                score=score,
                missing_points=missing_points,
                already_followed_up=already_followed_up,
                is_near_completion=is_near_completion,
            )

        # 3. Attempt LLM Structured Decision
        try:
            sys_prompt, user_prompt = build_interviewer_follow_up_prompt(
                role=role,
                parent_question_text=parent_question_text,
                target_competency=target_competency,
                ideal_rubric=ideal_rubric,
                candidate_answer=candidate_answer,
                missing_points=missing_points,
                evaluation_feedback=evaluation_feedback,
                already_followed_up=already_followed_up,
                is_near_completion=is_near_completion,
            )

            llm_decision, metrics = await self.ai_client.generate_structured_output(
                system_instruction=sys_prompt,
                user_prompt=user_prompt,
                schema_cls=LLMInterviewerDecisionOutput,
                operation_name="interviewer_follow_up_decision",
            )

            action_enum = FollowUpAction(llm_decision.action)
            is_fu = action_enum in (FollowUpAction.FOLLOW_UP, FollowUpAction.CHALLENGE, FollowUpAction.REINFORCE)

            return InterviewerDecisionOutput(
                action=action_enum,
                is_follow_up=is_fu,
                interviewer_utterance=llm_decision.interviewer_utterance,
                follow_up_question_text=llm_decision.follow_up_question_text if is_fu else None,
                topic_transition=llm_decision.topic_transition if not is_fu else None,
                target_competency=llm_decision.target_competency or target_competency,
                follow_up_depth_type=llm_decision.follow_up_depth_type if is_fu else None,
                rationale=llm_decision.rationale,
            )
        except Exception as exc:
            logger.warning(
                "LLM follow-up decision generation failed or timed out: %s. Engaging deterministic fallback.",
                exc,
            )
            return DeterministicConversationalFallback.decide(
                role=role,
                parent_question_text=parent_question_text,
                target_competency=target_competency,
                candidate_answer=candidate_answer,
                score=score,
                missing_points=missing_points,
                already_followed_up=already_followed_up,
                is_near_completion=is_near_completion,
            )
