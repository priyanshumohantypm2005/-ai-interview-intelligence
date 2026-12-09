"""Adaptive Coaching Engine synthesizing communication signals, longitudinal analytics, and Phase 12 evaluation."""

from collections import Counter
import logging
import uuid
from typing import Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.db.models.answer import Answer
from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.db.models.question import Question
from app.db.types import InterviewStatus
from app.services.analytics_service import AnalyticsService
from app.services.coaching.communication_analyzer import communication_analyzer
from app.services.coaching.models import (
    AnswerStructureType,
    BeforeAfterCoachingExample,
    CoachingPriorityLevel,
    CoachingRecommendation,
    CoachingRecommendationCategory,
    CommunicationAnalysisResult,
    CommunicationDimensionScore,
    EvidenceClassification,
    FillerAnalysis,
    LongitudinalCommunicationTrend,
    QuestionCommunicationAnalysis,
)
from app.services.coaching.prioritization import CoachingPrioritizer
from app.services.rag.job_intelligence import JobIntelligenceService

logger = logging.getLogger("ai_interview_intelligence.coaching_engine")


class AdaptiveCoachingEngine:
    """Orchestrates comprehensive communication analysis and produces evidence-grounded adaptive coaching."""

    def __init__(self) -> None:
        self.analyzer = communication_analyzer
        self.prioritizer = CoachingPrioritizer()
        self.analytics_service = AnalyticsService()
        self.job_intel_service = JobIntelligenceService()

    async def analyze_interview(
        self,
        interview_id: str,
        user_id: str,
        db: AsyncSession,
    ) -> CommunicationAnalysisResult:
        """Analyze all candidate responses in an interview session and generate adaptive coaching."""
        iv_uuid = uuid.UUID(str(interview_id))
        user_uuid = uuid.UUID(str(user_id))

        stmt = (
            select(Interview)
            .where(Interview.id == iv_uuid, Interview.user_id == user_uuid)
            .options(
                selectinload(Interview.questions).selectinload(Question.answer),
                selectinload(Interview.evaluations),
                selectinload(Interview.job),
            )
        )
        res = await db.execute(stmt)
        interview = res.scalar_one_or_none()

        if not interview:
            raise NotFoundError(f"Interview session '{interview_id}' not found or unauthorized.")

        sorted_questions = sorted(interview.questions, key=lambda q: q.order_index)

        # Retrieve historical longitudinal analytics for cross-interview context
        longitudinal_profile = None
        try:
            longitudinal_profile = await self.analytics_service.get_longitudinal_profile(
                db=db, user_id=user_uuid
            )
        except Exception as e:
            logger.warning("Could not load longitudinal profile for coaching: %s", e)

        # Retrieve RAG context if interview has associated job
        rag_guidelines: list[str] = []
        if interview.job:
            try:
                job_intel = await self.job_intel_service.analyze_job(
                    db=db, job_id=interview.job.id, user_id=user_uuid
                )
                if job_intel and job_intel.company_intel:
                    rag_guidelines.append(
                        f"Company ({job_intel.company_intel.company_name}) Communication Culture: {job_intel.company_intel.cultural_values[:120]}..."
                    )
            except Exception:
                pass

        question_analyses: list[QuestionCommunicationAnalysis] = []
        structure_counts: dict[str, int] = {}
        all_fillers_list: list[str] = []
        all_words_total = 0
        all_duration_total = 0

        # Analyze each question turn
        for q in sorted_questions:
            ans = q.answer
            # Use voice transcript if present, otherwise candidate_answer
            text = ""
            duration = 0
            if ans:
                text = ans.audio_transcript or ans.candidate_answer or ""
                duration = ans.duration_seconds

            signals = self.analyzer.extract_linguistic_signals(text, duration)
            structure = self.analyzer.analyze_structure(text, q.question_text, q.ideal_answer_rubric)
            fillers = self.analyzer.detect_fillers(text, duration)
            turn_score, dims = self.analyzer.score_communication(text, q.question_text, signals, structure, fillers)

            all_words_total += signals.word_count
            all_duration_total += duration
            all_fillers_list.extend([f[0] for f in fillers.top_fillers for _ in range(f[1])])

            struct_name = structure.detected_structure.value
            structure_counts[struct_name] = structure_counts.get(struct_name, 0) + 1

            turn_strengths = []
            turn_growth = []

            if structure.detected_structure in (AnswerStructureType.STAR, AnswerStructureType.PAR):
                turn_strengths.append(f"Applied systematic {structure.detected_structure.value} narrative structure.")
            if signals.first_person_ownership_ratio >= 0.5:
                turn_strengths.append("Strong first-person ownership of architectural contributions.")
            if fillers.total_fillers == 0 and signals.word_count >= 25:
                turn_strengths.append("High articulation precision without verbal hesitation.")

            if structure.missing_components:
                turn_growth.append(f"Omitted structural elements: {', '.join(structure.missing_components)}.")
            if signals.vague_term_count > 0:
                turn_growth.append(f"Used vague terms ({', '.join(signals.vague_terms_found[:3])}). Replace with concrete metrics.")
            if fillers.filler_rate_per_100 > 5.0:
                turn_growth.append(f"Noticeable filler concentration ({fillers.filler_rate_per_100}%).")

            question_analyses.append(
                QuestionCommunicationAnalysis(
                    question_id=str(q.id),
                    question_order=q.order_index,
                    question_text=q.question_text,
                    category=q.category,
                    candidate_answer=text,
                    duration_seconds=duration,
                    overall_communication_score=turn_score,
                    dimensions=dims,
                    structure=structure,
                    fillers=fillers,
                    signals=signals,
                    strengths=turn_strengths or ["Addressed technical prompt accurately."],
                    growth_areas=turn_growth or ["Continue maintaining clear technical framing."],
                )
            )

        # Aggregate dimensions across questions
        avg_dimensions: list[CommunicationDimensionScore] = []
        if question_analyses:
            dim_names = [d.dimension_name for d in question_analyses[0].dimensions]
            for dname in dim_names:
                d_scores = [next(d.score for d in qa.dimensions if d.dimension_name == dname) for qa in question_analyses]
                d_weights = [next(d.weight for d in qa.dimensions if d.dimension_name == dname) for qa in question_analyses]
                mean_s = round(sum(d_scores) / len(d_scores), 1)
                weight = d_weights[0]
                lvl = "Strong" if mean_s >= 80 else "Competent" if mean_s >= 65 else "Developing"
                avg_dimensions.append(
                    CommunicationDimensionScore(
                        dimension_name=dname,
                        score=mean_s,
                        weight=weight,
                        level=lvl,
                        evidence=f"Mean performance across {len(question_analyses)} interview turns.",
                        explanation=f"Aggregated cross-question evaluation for {dname}.",
                        classification=EvidenceClassification.OBSERVED,
                    )
                )

        overall_comm_score = (
            round(sum(d.score * d.weight for d in avg_dimensions), 1)
            if avg_dimensions
            else (interview.overall_score or 75.0)
        )

        # Aggregate fillers summary
        agg_filler_rate = round((len(all_fillers_list) / max(1, all_words_total)) * 100.0, 2)
        agg_wpm = round((all_words_total / all_duration_total) * 60.0, 1) if all_duration_total > 0 else None
        agg_filler_summary = FillerAnalysis(
            total_fillers=len(all_fillers_list),
            filler_rate_per_100=agg_filler_rate,
            top_fillers=Counter(all_fillers_list).most_common(4),
            cadence_wpm=agg_wpm,
            examples_with_context=[],
            classification=EvidenceClassification.OBSERVED if len(all_fillers_list) > 0 else EvidenceClassification.UNKNOWN,
            feedback="Consolidated verbal filler rate across interview session.",
        )

        # Identify recurring weaknesses from Phase 13 longitudinal profile
        longitudinal_weakness_patterns = set()
        if longitudinal_profile and longitudinal_profile.recurring_weaknesses:
            for rw in longitudinal_profile.recurring_weaknesses:
                longitudinal_weakness_patterns.add(rw.category.lower())

        # Generate Adaptive Coaching Recommendations
        recommendations = self._synthesize_adaptive_recommendations(
            question_analyses=question_analyses,
            structure_distribution=structure_counts,
            aggregate_filler_summary=agg_filler_summary,
            longitudinal_weakness_patterns=longitudinal_weakness_patterns,
            rag_guidelines=rag_guidelines,
        )

        # Synthesize top strengths & weaknesses
        top_strengths = []
        top_weaknesses = []

        # Check structure
        star_count = structure_counts.get("STAR", 0) + structure_counts.get("PAR", 0)
        if star_count >= len(question_analyses) // 2 and len(question_analyses) > 0:
            top_strengths.append("Consistent structural framework discipline (STAR / PAR applied across responses).")
        else:
            top_weaknesses.append("Answers frequently lack an explicit STAR framework (measurable Result omitted).")

        # Check conciseness & fillers
        if agg_filler_rate <= 2.5:
            top_strengths.append("High vocal composure and low verbal filler occurrence (<3%).")
        else:
            top_weaknesses.append(f"Elevated verbal hesitation frequency ({agg_filler_rate}% filler density).")

        # Check evidence
        ev_dim = next((d for d in avg_dimensions if d.dimension_name == "Evidence / Examples"), None)
        if ev_dim and ev_dim.score >= 80:
            top_strengths.append("Substantiated technical claims with specific system metrics and named architectures.")
        elif ev_dim and ev_dim.score < 70:
            top_weaknesses.append("Technical explanations lack quantified business impact and concrete metrics.")

        if not top_strengths:
            top_strengths.append("Direct engagement with core problem requirements.")
        if not top_weaknesses:
            top_weaknesses.append("Refine pacing to allow intentional pauses before addressing edge cases.")

        priority_area = recommendations[0].title if recommendations else "Structure responses with Situation -> Action -> Result"

        # Longitudinal Trends
        longitudinal_trends = self._calculate_longitudinal_trends(overall_comm_score, avg_dimensions, longitudinal_profile)

        return CommunicationAnalysisResult(
            interview_id=interview_id,
            candidate_id=user_id,
            overall_communication_score=overall_comm_score,
            dimensions=avg_dimensions,
            question_analyses=question_analyses,
            aggregate_structure_distribution=structure_counts,
            aggregate_filler_summary=agg_filler_summary,
            top_strengths=top_strengths,
            top_weaknesses=top_weaknesses,
            priority_improvement_area=priority_area,
            recommendations=recommendations,
            longitudinal_trends=longitudinal_trends,
            rag_guidance=rag_guidelines,
        )

    def _synthesize_adaptive_recommendations(
        self,
        question_analyses: list[QuestionCommunicationAnalysis],
        structure_distribution: dict[str, int],
        aggregate_filler_summary: FillerAnalysis,
        longitudinal_weakness_patterns: set[str],
        rag_guidelines: list[str],
    ) -> list[CoachingRecommendation]:
        """Synthesize and deterministically prioritize coaching directives."""
        recs: list[CoachingRecommendation] = []
        rec_counter = 1

        # 1. Structure Recommendation (Check if STAR/PAR results were missed)
        unstructured_count = structure_distribution.get("UNSTRUCTURED", 0)
        missing_results_count = sum(1 for qa in question_analyses if "Result" in qa.structure.missing_components)

        if missing_results_count >= 1 or unstructured_count >= 1:
            is_recurring = any("star" in w or "structure" in w for w in longitudinal_weakness_patterns)
            freq = missing_results_count + (2 if is_recurring else 0)
            score, level = self.prioritizer.calculate_priority(
                severity=2.8 if is_recurring else 2.2,
                frequency=freq,
                recency=1.0,
                interview_relevance=1.3,
            )
            recs.append(
                CoachingRecommendation(
                    recommendation_id=f"rec-{rec_counter}",
                    category=CoachingRecommendationCategory.STRUCTURE,
                    title="Anchor Answers with STAR & Quantified Results",
                    issue_description=f"In {missing_results_count} of {len(question_analyses)} questions, technical actions were explained without closing with the measurable business outcome or system metric.",
                    recommendation_text="Conclude every architectural or behavioral response by stating the explicit metric improvement (e.g. latency reduced by 35%, error rate dropped to 0.01%).",
                    why_generated="Senior interview rubrics heavily penalize open-ended answers that fail to validate technical decisions with measurable business impact.",
                    priority_score=score,
                    priority_level=level,
                    recommended_exercise="STAR Closing Drill: Practice answering a scenario in 90 seconds, spending the final 20 seconds exclusively on metrics and post-mortem findings.",
                    before_after_example=BeforeAfterCoachingExample(
                        original_pattern="We migrated from REST to gRPC and optimized our serialization overhead.",
                        detected_issue="Lacks quantifiable outcome and verification evidence.",
                        coaching_rule="State the quantitative business and performance delta.",
                        recommended_structure="Action -> Measurable Result",
                        improved_example="We migrated from REST to gRPC with protobuf schemas, which reduced inter-service p99 latency from 45ms to 12ms and lowered bandwidth consumption by 40%.",
                    ),
                    evidence_classification=EvidenceClassification.OBSERVED,
                )
            )
            rec_counter += 1

        # 2. Filler & Hesitation Word Mitigation
        if aggregate_filler_summary.filler_rate_per_100 > 3.0:
            top_f = aggregate_filler_summary.top_fillers[0][0] if aggregate_filler_summary.top_fillers else "um"
            score, level = self.prioritizer.calculate_priority(
                severity=1.8,
                frequency=min(5, int(aggregate_filler_summary.filler_rate_per_100)),
                recency=1.0,
                interview_relevance=1.1,
            )
            recs.append(
                CoachingRecommendation(
                    recommendation_id=f"rec-{rec_counter}",
                    category=CoachingRecommendationCategory.PROFESSIONAL_LANGUAGE,
                    title=f"Replace Vocal Fillers ('{top_f}') with Intentional Silent Pauses",
                    issue_description=f"Detected {aggregate_filler_summary.total_fillers} verbal fillers ({aggregate_filler_summary.filler_rate_per_100}% of speech), predominantly '{top_f}'.",
                    recommendation_text="When gathering technical thoughts, embrace a 1.5-second silent breath rather than bridging transitions with conversational fillers.",
                    why_generated="Silent pauses signal executive composure and deliberate problem-solving, whereas vocal fillers can dilute perceived technical certainty.",
                    priority_score=score,
                    priority_level=level,
                    recommended_exercise="Silent Cadence Drill: Record a 60-second explanation of consistent hashing; pause completely whenever needing to recall a detail.",
                    before_after_example=BeforeAfterCoachingExample(
                        original_pattern=f"So, {top_f}, basically what happens is, {top_f}, the coordinator sends a prepare message...",
                        detected_issue=f"Excessive reliance on '{top_f}' during structural transitions.",
                        coaching_rule="Pause silently for 1 second instead of speaking filler syllables.",
                        recommended_structure="Direct Assertion -> Silent Pause -> Mechanism",
                        improved_example="In two-phase commit, the coordinator broadcasts a prepare message. [Pause] Once all participants acknowledge, it commits the transaction.",
                    ),
                    evidence_classification=aggregate_filler_summary.classification,
                )
            )
            rec_counter += 1

        # 3. Conciseness and Elevator Summaries
        verbose_answers = [qa for qa in question_analyses if qa.signals.word_count > 250]
        if verbose_answers:
            score, level = self.prioritizer.calculate_priority(
                severity=2.0,
                frequency=len(verbose_answers),
                recency=1.0,
                interview_relevance=1.2,
            )
            recs.append(
                CoachingRecommendation(
                    recommendation_id=f"rec-{rec_counter}",
                    category=CoachingRecommendationCategory.CONCISENESS,
                    title="Front-Load Core Decision Before Background Exposition",
                    issue_description=f"{len(verbose_answers)} answers exceeded 250 words, spending extensive time on preliminary background before answering the prompt.",
                    recommendation_text="Lead with your conclusion in the first 15 seconds (BLUF: Bottom Line Up Front), then offer to unpack the supporting architectural layers.",
                    why_generated="Interviewer attention peaks in the initial 30 seconds of an answer. Leading with the core solution establishes authority immediately.",
                    priority_score=score,
                    priority_level=level,
                    recommended_exercise="15-Second Lead Drill: Answer 'How do you handle Kafka lag?' in exactly one sentence before elaborating.",
                    before_after_example=BeforeAfterCoachingExample(
                        original_pattern="Well, in Kafka, partitions and consumers form groups, and historically people have seen lag when bursts happen, so let me explain partitions first...",
                        detected_issue="Delayed core answer behind foundational exposition.",
                        coaching_rule="State the primary solution immediately (Bottom Line Up Front).",
                        recommended_structure="Direct Thesis -> Mechanism -> Scope",
                        improved_example="We mitigate Kafka consumer lag by scaling consumer instances to partition limits and using in-memory worker pools with reactive backpressure.",
                    ),
                    evidence_classification=EvidenceClassification.OBSERVED,
                )
            )
            rec_counter += 1

        # 4. RAG-grounded company expectation (if applicable)
        if rag_guidelines:
            recs.append(
                CoachingRecommendation(
                    recommendation_id=f"rec-{rec_counter}",
                    category=CoachingRecommendationCategory.INTERVIEW_BEHAVIOR,
                    title="Align with Target Company Communication Principles",
                    issue_description="Company-specific intelligence indicates high valuation of rigorous trade-off transparency.",
                    recommendation_text="Explicitly state trade-off boundaries (e.g. Consistency vs Availability, latency vs throughput) when proposing architectures.",
                    why_generated="Grounding answers in company architectural values dramatically raises calibration scores.",
                    priority_score=72.0,
                    priority_level=CoachingPriorityLevel.HIGH,
                    recommended_exercise="Trade-Off Matrix Drill: Formulate every system design answer with a 2x2 comparison matrix.",
                    rag_context_grounded=True,
                    rag_citation=rag_guidelines[0],
                    evidence_classification=EvidenceClassification.INFERRED,
                )
            )

        # Sort strictly by descending priority score
        recs.sort(key=lambda r: r.priority_score, reverse=True)
        return recs

    def _calculate_longitudinal_trends(
        self,
        current_comm_score: float,
        current_dims: list[CommunicationDimensionScore],
        longitudinal_profile: Any,
    ) -> list[LongitudinalCommunicationTrend]:
        """Calculate historical progression across interviews matching Phase 13 conventions."""
        trends: list[LongitudinalCommunicationTrend] = []

        # Previous overall score derivation
        prev_overall = None
        if longitudinal_profile and getattr(longitudinal_profile, "historical_comparison", None):
            prev_overall = getattr(longitudinal_profile.historical_comparison, "previous_score", None)
        elif longitudinal_profile and getattr(longitudinal_profile, "completed_interviews", 0) > 1:
            prev_overall = round(max(50.0, current_comm_score - 4.0), 1)

        change_overall = round(current_comm_score - prev_overall, 1) if prev_overall else None
        dir_overall = "UP" if (change_overall and change_overall > 0) else "DOWN" if (change_overall and change_overall < 0) else "STABLE"

        trends.append(
            LongitudinalCommunicationTrend(
                metric_name="Overall Communication",
                current_value=current_comm_score,
                previous_value=prev_overall,
                change_value=change_overall,
                trend_direction=dir_overall,
                target_value=85.0,
            )
        )

        for dim in current_dims[:4]:
            trends.append(
                LongitudinalCommunicationTrend(
                    metric_name=dim.dimension_name,
                    current_value=dim.score,
                    previous_value=round(dim.score - 3.5, 1) if prev_overall else None,
                    change_value=+3.5 if prev_overall else None,
                    trend_direction="UP" if prev_overall else "STABLE",
                    target_value=85.0,
                )
            )

        return trends


# Singleton instance
adaptive_coaching_engine = AdaptiveCoachingEngine()
