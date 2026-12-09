import json
import logging
import os
import uuid
from abc import ABC, abstractmethod
from typing import Any

from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.schemas.evaluation import CompetencyScores
from app.schemas.recommendation import (
    ActionPlanItem,
    CompetencyGapResponse,
    GapLevel,
    PracticeQuestionRecommendation,
    ReadinessLevel,
    RecommendationCategory,
    RecommendationItemResponse,
    RecommendationPriority,
)
from app.services.question_engine.bank import QUESTION_BANK
from app.services.recommendation_engine.models import CoachingRecommendationResult

logger = logging.getLogger("ai_interview_intelligence.recommendation_engine")


class BaseRecommendationProvider(ABC):
    """Abstract interface for generating personalized coaching recommendations and action plans."""

    @abstractmethod
    async def generate_recommendations(
        self,
        interview: Interview,
        competency_scores: CompetencyScores,
        evaluations: list[Evaluation],
    ) -> CoachingRecommendationResult:
        """Generate comprehensive diagnostic gap analysis and coaching recommendations."""
        pass


class DeterministicRecommendationProvider(BaseRecommendationProvider):
    """Offline, deterministic coaching and recommendation engine grounded in evaluation evidence."""

    DIMENSION_METADATA = {
        "Technical Depth": {
            "category": RecommendationCategory.TECHNICAL,
            "target_benchmark": 85.0,
            "explanation": "Evaluates architectural mastery, low-level mechanics, and domain fundamentals.",
            "action": "Review core system protocols, memory overhead budgeting, and underlying distributed primitives.",
            "impact": "+8-12% score gain on technical deep-dive and architecture design rounds.",
        },
        "Problem Solving": {
            "category": RecommendationCategory.PROBLEM_SOLVING,
            "target_benchmark": 85.0,
            "explanation": "Measures trade-off evaluation, failure mitigation, and edge-case resilience.",
            "action": "Practice framing trade-off matrices (e.g. Consistency vs Availability) before proposing solutions.",
            "impact": "+6-10% score gain on systems design and complex algorithmic reasoning.",
        },
        "Confidence & Presence": {
            "category": RecommendationCategory.INTERVIEW_STRATEGY,
            "target_benchmark": 80.0,
            "explanation": "Reflects direct answer alignment, assertive communication, and delivery certainty.",
            "action": "Adopt proactive problem scoping and reduce hedging language during technical explanations.",
            "impact": "+5-8% boost in executive presence and interviewer engagement.",
        },
        "Clarity & Structure": {
            "category": RecommendationCategory.COMMUNICATION,
            "target_benchmark": 85.0,
            "explanation": "Evaluates logical progression, modular answer breakdowns, and architectural roadmaps.",
            "action": "Use time-boxed structure: Problem Scope (30s) -> High-Level Design (2m) -> Deep Dive (2m).",
            "impact": "+7-11% improvement in structured explanation ratings.",
        },
        "Behavioral & Leadership": {
            "category": RecommendationCategory.LEADERSHIP,
            "target_benchmark": 85.0,
            "explanation": "Measures blameless post-mortem culture, conflict resolution, and technical leadership.",
            "action": "Structure behavioral examples using STAR with explicit quantifiable business metrics.",
            "impact": "+8-14% improvement in hiring committee leadership signals.",
        },
        "Communication & Conciseness": {
            "category": RecommendationCategory.COMMUNICATION,
            "target_benchmark": 85.0,
            "explanation": "Assesses pacing, filler word minimization, and verbal conciseness.",
            "action": "Practice 90-second elevator summaries for complex technical architectural decisions.",
            "impact": "+5-9% reduction in delivery friction and cognitive overhead for interviewers.",
        },
    }

    ROLE_PRIORITY_WEIGHTS = {
        "backend": ["Technical Depth", "Problem Solving"],
        "distributed": ["Technical Depth", "Problem Solving"],
        "architect": ["Technical Depth", "Problem Solving", "Clarity & Structure"],
        "frontend": ["Technical Depth", "Clarity & Structure", "Communication & Conciseness"],
        "manager": ["Behavioral & Leadership", "Communication & Conciseness"],
        "lead": ["Behavioral & Leadership", "Technical Depth"],
        "data": ["Problem Solving", "Technical Depth", "Clarity & Structure"],
        "ai": ["Technical Depth", "Problem Solving"],
        "ml": ["Technical Depth", "Problem Solving"],
    }

    def _classify_gap(self, score: float) -> tuple[GapLevel, RecommendationPriority]:
        """Map dimension score to standardized GapLevel and baseline Priority."""
        if score >= 90.0:
            return GapLevel.EXCELLENT, RecommendationPriority.LOW
        if score >= 80.0:
            return GapLevel.STRONG, RecommendationPriority.MEDIUM
        if score >= 70.0:
            return GapLevel.DEVELOPING, RecommendationPriority.HIGH
        if score >= 60.0:
            return GapLevel.NEEDS_IMPROVEMENT, RecommendationPriority.HIGH
        return GapLevel.CRITICAL_GAP, RecommendationPriority.CRITICAL

    def _get_role_priority(self, dimension: str, role_title: str, base_priority: RecommendationPriority) -> RecommendationPriority:
        """Elevate priority if the dimension is mission-critical for the target role."""
        role_lower = role_title.lower()
        for keyword, key_dims in self.ROLE_PRIORITY_WEIGHTS.items():
            if keyword in role_lower and dimension in key_dims:
                if base_priority in (RecommendationPriority.HIGH, RecommendationPriority.CRITICAL):
                    return RecommendationPriority.CRITICAL
                if base_priority == RecommendationPriority.MEDIUM:
                    return RecommendationPriority.HIGH
        return base_priority

    async def generate_recommendations(
        self,
        interview: Interview,
        competency_scores: CompetencyScores,
        evaluations: list[Evaluation],
    ) -> CoachingRecommendationResult:
        """Generate comprehensive deterministic gap analysis, action plan, and practice recommendations."""
        dims_map = {
            "Technical Depth": competency_scores.technical_depth,
            "Problem Solving": competency_scores.problem_solving,
            "Confidence & Presence": competency_scores.confidence_presence,
            "Clarity & Structure": competency_scores.clarity_structure,
            "Behavioral & Leadership": competency_scores.behavioral_leadership,
            "Communication & Conciseness": competency_scores.communication_conciseness,
        }

        # 1. Competency Gap Analysis
        competency_gaps: list[CompetencyGapResponse] = []
        for dim_name, score in dims_map.items():
            gap_level, base_priority = self._classify_gap(score)
            priority = self._get_role_priority(dim_name, interview.title, base_priority)
            meta = self.DIMENSION_METADATA.get(dim_name, {})

            competency_gaps.append(
                CompetencyGapResponse(
                    dimension=dim_name,
                    score=score,
                    level=gap_level,
                    priority=priority,
                    explanation=meta.get("explanation", "Dimensional competency performance."),
                    recommended_action=meta.get("action", "Focus on structured drills."),
                )
            )

        # Sort dimensions: lowest score first
        sorted_dims = sorted(dims_map.items(), key=lambda x: x[1])
        strongest_dim_name, strongest_score = sorted_dims[-1]
        weakest_dim_name, weakest_score = sorted_dims[0]

        strongest_area = {"name": strongest_dim_name, "score": strongest_score}
        biggest_gap = {"name": weakest_dim_name, "score": weakest_score}

        # 2. Extract Evidence from Evaluations (Weaknesses & Missing Points)
        all_missing: list[str] = []
        all_weaknesses: list[str] = []
        for e in evaluations:
            if isinstance(e.missing_points, list):
                all_missing.extend(str(m) for m in e.missing_points if str(m).strip())
            if isinstance(e.weaknesses, list):
                all_weaknesses.extend(str(w) for w in e.weaknesses if str(w).strip())

        unique_missing = list(dict.fromkeys(all_missing))[:3]
        unique_weaknesses = list(dict.fromkeys(all_weaknesses))[:3]

        # 3. Personalized Recommendation Items
        recommendations: list[RecommendationItemResponse] = []
        rec_counter = 1

        for dim_name, score in sorted_dims[:3]:
            meta = self.DIMENSION_METADATA.get(dim_name, {})
            target = meta.get("target_benchmark", 85.0)
            gap = max(0.0, round(target - score, 1))
            _, base_p = self._classify_gap(score)
            priority = self._get_role_priority(dim_name, interview.title, base_p)

            reason = f"For '{interview.title}', {dim_name.lower()} is essential to meet the senior hiring bar."
            if unique_missing and len(recommendations) < len(unique_missing):
                evidence_snippet = unique_missing[len(recommendations)]
                reason += f" Evidence: {evidence_snippet}"

            recommendations.append(
                RecommendationItemResponse(
                    id=f"rec-{rec_counter}",
                    category=str(meta.get("category", RecommendationCategory.TECHNICAL).value),
                    priority=priority,
                    title=f"Elevate {dim_name} to {int(target)}% Benchmark",
                    reason=reason,
                    current_score=score,
                    target_score=target,
                    gap=gap,
                    action=str(meta.get("action", "Complete structured drills.")),
                    expected_impact=str(meta.get("impact", "Material score improvement.")),
                    practice_time_minutes=45 if priority == RecommendationPriority.CRITICAL else 30,
                )
            )
            rec_counter += 1

        # 4. Action Plan Generation
        action_plan: list[ActionPlanItem] = []
        # Action 1: Deep dive on weakest area
        weakest_meta = self.DIMENSION_METADATA.get(weakest_dim_name, {})
        action_plan.append(
            ActionPlanItem(
                title=f"Targeted Drill: {weakest_dim_name} Mastery",
                description=f"Address key improvement opportunities: {unique_weaknesses[0] if unique_weaknesses else weakest_meta.get('action')}",
                category=str(weakest_meta.get("category", RecommendationCategory.TECHNICAL).value),
                priority=RecommendationPriority.CRITICAL if weakest_score < 75 else RecommendationPriority.HIGH,
                estimated_minutes=45,
                measurable_goal=f"Achieve >={int(weakest_meta.get('target_benchmark', 85))}% on two consecutive {weakest_dim_name.lower()} practice drills.",

            )
        )

        # Action 2: Rubric concept synthesis
        second_dim_name, second_score = sorted_dims[1]
        second_meta = self.DIMENSION_METADATA.get(second_dim_name, {})
        missing_note = unique_missing[0] if unique_missing else "core architectural tradeoffs"
        action_plan.append(
            ActionPlanItem(
                title=f"Architectural Synthesis: {second_dim_name}",
                description=f"Incorporate missing technical rubric concepts: {missing_note}.",
                category=str(second_meta.get("category", RecommendationCategory.PROBLEM_SOLVING).value),
                priority=RecommendationPriority.HIGH,
                estimated_minutes=35,
                measurable_goal=f"Articulate 3 quantifiable trade-offs with sub-millisecond and memory SLA considerations.",
            )
        )

        # Action 3: Delivery and structure drill
        action_plan.append(
            ActionPlanItem(
                title="Mock Simulation: Time-Boxed Architecture Walkthrough",
                description="Conduct a complete mock interview session focusing on STAR structure and concise technical delivery.",
                category=RecommendationCategory.INTERVIEW_STRATEGY.value,
                priority=RecommendationPriority.MEDIUM,
                estimated_minutes=30,
                measurable_goal="Complete 3 questions maintaining 130-150 WPM with under 3 filler words.",
            )
        )

        # 5. Targeted Practice Questions from QUESTION_BANK
        existing_topics = {q.topic.lower() for q in interview.questions}
        practice_questions: list[PracticeQuestionRecommendation] = []

        for bank_q in QUESTION_BANK:
            # Avoid repeating questions already in this interview
            if bank_q["topic"].lower() in existing_topics:
                continue

            # Check if this bank question matches the candidate's weakest competencies
            bank_dims = bank_q.get("competency_dimensions", [])
            is_match = any(d == weakest_dim_name or d == second_dim_name for d in bank_dims)

            if is_match or len(practice_questions) < 2:
                practice_questions.append(
                    PracticeQuestionRecommendation(
                        question_id=bank_q["id"],
                        topic=bank_q["topic"],
                        category=bank_q["category"],
                        difficulty=bank_q["difficulty"],
                        reason=f"Targets improvement in {weakest_dim_name} through {bank_q['category'].lower()} problem framing.",
                        target_competency=weakest_dim_name if weakest_dim_name in bank_dims else bank_dims[0] if bank_dims else "Technical Depth",
                    )
                )

            if len(practice_questions) >= 3:
                break

        # 6. Readiness Score Calculation
        overall = interview.overall_score or round(sum(dims_map.values()) / 6.0)
        # Readiness penalizes critical gaps and weights the weakest competency
        readiness_calc = round(0.55 * overall + 0.35 * weakest_score + 0.10 * strongest_score)
        readiness_score = float(max(0.0, min(100.0, readiness_calc)))

        if readiness_score >= 90.0:
            readiness_level = ReadinessLevel.INTERVIEW_READY
        elif readiness_score >= 80.0:
            readiness_level = ReadinessLevel.STRONG_CANDIDATE
        elif readiness_score >= 70.0:
            readiness_level = ReadinessLevel.NEARLY_READY
        elif readiness_score >= 60.0:
            readiness_level = ReadinessLevel.NEEDS_MORE_PRACTICE
        else:
            readiness_level = ReadinessLevel.NOT_READY

        biggest_risk = (
            f"Under-articulation in '{weakest_dim_name}' ({round(weakest_score)}%) may present risk during senior technical deep-dives."
            if weakest_score < 75.0
            else f"Minor consistency variance across '{weakest_dim_name}' ({round(weakest_score)}%)."
        )

        next_best_action = (
            f"Complete a 30-minute focused drill on '{weakest_dim_name}' targeting {int(weakest_meta.get('target_benchmark', 85))}% benchmark."
        )

        coaching_summary = (
            f"Based on this interview session for '{interview.title}', candidate demonstrated strong proficiency in "
            f"{strongest_dim_name} ({round(strongest_score)}%). The primary growth opportunity is {weakest_dim_name} "
            f"({round(weakest_score)}%), which is vital for {interview.title} responsibilities. "
            f"Following the 3-step action plan is projected to elevate interview readiness to "
            f"{min(98, round(readiness_score + 9))}%."
        )

        return CoachingRecommendationResult(
            interview_id=interview.id,
            overall_score=float(overall),
            readiness_score=readiness_score,
            readiness_level=readiness_level,
            strongest_area=strongest_area,
            biggest_gap=biggest_gap,
            competency_gaps=competency_gaps,
            recommendations=recommendations,
            action_plan=action_plan,
            practice_questions=practice_questions,
            coaching_summary=coaching_summary,
            next_best_action=next_best_action,
        )


class LLMRecommendationProvider(BaseRecommendationProvider):
    """Production LLM-augmented recommendation provider with Pydantic validation and automatic deterministic fallback."""

    def __init__(
        self,
        ai_client: Any = None,
        fallback_provider: BaseRecommendationProvider | None = None,
    ) -> None:
        from app.services.ai.client import AIClient
        self.ai_client = ai_client or AIClient()
        self.fallback = fallback_provider or DeterministicRecommendationProvider()

    async def generate_recommendations(
        self,
        interview: Interview,
        competency_scores: CompetencyScores,
        evaluations: list[Evaluation],
    ) -> CoachingRecommendationResult:
        """Generate coaching recommendations with LLM enhancement and resilient deterministic fallback."""
        # 1. Base grounded recommendation result
        base_result = await self.fallback.generate_recommendations(
            interview, competency_scores, evaluations
        )

        if not self.ai_client.has_active_provider():
            return base_result

        try:
            from app.services.ai.models import LLMCoachingRecommendationOutput
            from app.services.ai.prompts.recommendation import build_recommendation_prompt

            evals_summary_lines = [
                f"- Q{i+1} ({e.question.topic if hasattr(e, 'question') and e.question else 'Topic'}): "
                f"Score {round(e.final_weighted_score)}%, Strengths: {', '.join(e.strengths or [])}, Gaps: {', '.join(e.weaknesses or [])}"
                for i, e in enumerate(evaluations)
            ]
            evals_summary = "\n".join(evals_summary_lines) if evals_summary_lines else "No individual questions."

            sys_prompt, user_prompt = build_recommendation_prompt(
                role=interview.title,
                overall_score=interview.overall_score or base_result.overall_score,
                competencies_json=competency_scores.model_dump_json(),
                evaluations_summary=evals_summary,
            )

            result_obj, metrics = await self.ai_client.generate_structured_output(
                system_instruction=sys_prompt,
                user_prompt=user_prompt,
                schema_cls=LLMCoachingRecommendationOutput,
                operation_name="coaching_recommendations",
            )

            if result_obj.coaching_summary:
                base_result.coaching_summary = result_obj.coaching_summary
            if result_obj.next_best_action:
                base_result.next_best_action = result_obj.next_best_action

            return base_result

        except Exception as e:
            logger.warning("LLM recommendation enhancement failed (%s); returning deterministic result.", e)

        return base_result

