"""Deterministic rule-based conversational interviewer fallback engine."""

from typing import Sequence
from app.schemas.conversational import FollowUpAction, InterviewerDecisionOutput


class DeterministicConversationalFallback:
    """Provides deterministic, production-reliable interviewer decisions when LLM is unavailable."""

    @staticmethod
    def decide(
        role: str,
        parent_question_text: str,
        target_competency: str,
        candidate_answer: str,
        score: float = 75.0,
        missing_points: Sequence[str] | None = None,
        already_followed_up: bool = False,
        is_near_completion: bool = False,
    ) -> InterviewerDecisionOutput:
        cleaned_answer = candidate_answer.strip()
        word_count = len(cleaned_answer.split())
        lower_ans = cleaned_answer.lower()

        # 1. Budget & completion check
        if already_followed_up or is_near_completion:
            return InterviewerDecisionOutput(
                action=FollowUpAction.CONTINUE,
                is_follow_up=False,
                interviewer_utterance="Understood. That gives me good signal on this topic. Let's move forward.",
                follow_up_question_text=None,
                topic_transition=None,
                target_competency=target_competency,
                follow_up_depth_type=None,
                rationale="Interview budget preserved; moving to next topic in session plan.",
            )

        # 2. Strong answer: Challenge with failure/partition handling
        if score >= 82.0 or word_count >= 80:
            return InterviewerDecisionOutput(
                action=FollowUpAction.CHALLENGE,
                is_follow_up=True,
                interviewer_utterance="That covers the primary happy path clearly. Let's examine the failure modes.",
                follow_up_question_text="How does your architecture detect and recover from node failures or network partitions without incurring data loss or split-brain?",
                topic_transition=None,
                target_competency=target_competency,
                follow_up_depth_type="failure_handling",
                rationale="Candidate demonstrated strong baseline; challenging with distributed failure recovery.",
            )

        # 3. Incomplete or overly brief answer
        if word_count < 8:
            return InterviewerDecisionOutput(
                action=FollowUpAction.REINFORCE,
                is_follow_up=True,
                interviewer_utterance="Let's unpack that a bit more. Could you walk me through the specific architectural components and trade-offs you would prioritize?",
                follow_up_question_text="Could you walk me through the specific architectural components and trade-offs you would prioritize?",
                topic_transition=None,
                target_competency=target_competency,
                follow_up_depth_type="clarification",
                rationale="Initial response was brief; requesting structured elaboration.",
            )

        # 4. Specific technology mentions warranting targeted technical probes
        if any(w in lower_ans for w in ["database", "postgres", "sql", "datastore", "db", "sharding"]):
            return InterviewerDecisionOutput(
                action=FollowUpAction.FOLLOW_UP,
                is_follow_up=True,
                interviewer_utterance="You focused on the datastore layer. How would you handle read scaling and replication lag if traffic increased tenfold?",
                follow_up_question_text="How would you approach read scaling, replication lag, and connection pooling under a sudden 10x traffic spike?",
                topic_transition=None,
                target_competency=target_competency,
                follow_up_depth_type="scalability",
                rationale="Candidate specified a datastore; probing read-scaling capacity and replication boundaries.",
            )

        if any(w in lower_ans for w in ["queue", "kafka", "redis", "cache", "async", "event"]):
            return InterviewerDecisionOutput(
                action=FollowUpAction.FOLLOW_UP,
                is_follow_up=True,
                interviewer_utterance="That touches on asynchronous decoupling. What happens if consumers fall behind or the message broker experiences a network partition?",
                follow_up_question_text="How would your design handle backpressure, dead-letter reprocessing, and message deduplication during downstream outages?",
                topic_transition=None,
                target_competency=target_competency,
                follow_up_depth_type="failure_handling",
                rationale="Candidate introduced asynchronous messaging; probing partition tolerance and backpressure.",
            )

        # 4. Strong answer: Challenge with failure/partition handling
        if score >= 82.0 or word_count >= 80:
            return InterviewerDecisionOutput(
                action=FollowUpAction.CHALLENGE,
                is_follow_up=True,
                interviewer_utterance="That covers the primary happy path clearly. Let's examine the failure modes.",
                follow_up_question_text="How does your architecture detect and recover from node failures or network partitions without incurring data loss or split-brain?",
                topic_transition=None,
                target_competency=target_competency,
                follow_up_depth_type="failure_handling",
                rationale="Candidate demonstrated strong baseline; challenging with distributed failure recovery.",
            )

        # 5. Missing points from rubric
        if missing_points:
            gap_summary = missing_points[0]
            return InterviewerDecisionOutput(
                action=FollowUpAction.FOLLOW_UP,
                is_follow_up=True,
                interviewer_utterance=f"Good start. Let's look closer at how you'd address {gap_summary.lower()}.",
                follow_up_question_text=f"How would you specifically design for {gap_summary} in this environment?",
                topic_transition=None,
                target_competency=target_competency,
                follow_up_depth_type="trade_offs",
                rationale=f"Evaluator rubric highlighted opportunity to explore {gap_summary}.",
            )

        # Default: CONTINUE
        return InterviewerDecisionOutput(
            action=FollowUpAction.CONTINUE,
            is_follow_up=False,
            interviewer_utterance="Understood. That covers the key expectations. Let's continue to the next problem.",
            follow_up_question_text=None,
            topic_transition=None,
            target_competency=target_competency,
            follow_up_depth_type=None,
            rationale="Baseline competency verified; continuing planned interview sequence.",
        )
