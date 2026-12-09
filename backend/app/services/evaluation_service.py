import json
import logging
import re
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import BadRequestError, NotFoundError
from app.db.models.answer import Answer
from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.db.models.question import Question
from app.db.types import InterviewStatus
from app.schemas.evaluation import (
    CalibrationMetadataSchema,
    CompetencyEvaluationInsight,
    CompetencyScores,
    DimensionEvaluationSchema,
    EvidenceLedgerSchema,
    InterviewReportResponse,
    QuestionEvaluationResponse,
    SpeechTelemetry,
)
from app.services.evaluation_engine import (
    BaseEvaluationProvider,
    DeterministicEvaluationProvider,
    LLMEvaluationProvider,
    QuestionEvaluationResult,
)

logger = logging.getLogger("ai_interview_intelligence.evaluation_service")


def serialize_evaluation_feedback(eval_result: QuestionEvaluationResult) -> str:
    """Encode structured Phase 12 dimensions, evidence ledger, and calibration into feedback summary."""
    meta = {
        "rubric_type": eval_result.rubric_type,
        "confidence": eval_result.confidence,
        "dimensions": [
            {
                "dimension_name": d.dimension_name,
                "score": d.score,
                "max_score": d.max_score,
                "weight": d.weight,
                "level": d.level,
                "evidence": d.evidence,
                "explanation": d.explanation,
                "confidence": d.confidence,
            }
            for d in eval_result.dimensions
        ],
        "evidence_ledger": {
            "observed_evidence": eval_result.evidence_ledger.observed_evidence,
            "inferred_evidence": eval_result.evidence_ledger.inferred_evidence,
            "unknown_evidence": eval_result.evidence_ledger.unknown_evidence,
            "negative_evidence": eval_result.evidence_ledger.negative_evidence,
        }
        if eval_result.evidence_ledger
        else None,
        "calibration": {
            "seniority_standard": eval_result.calibration.seniority_standard,
            "difficulty_level": eval_result.calibration.difficulty_level,
            "rubric_type": eval_result.calibration.rubric_type,
            "raw_score": eval_result.calibration.raw_score,
            "calibrated_score": eval_result.calibration.calibrated_score,
            "adjustment_reason": eval_result.calibration.adjustment_reason,
            "evaluator_confidence": eval_result.calibration.evaluator_confidence,
        }
        if eval_result.calibration
        else None,
    }
    return f"{eval_result.feedback_summary}\n\n<!-- EVAL_METADATA: {json.dumps(meta)} -->"


def deserialize_question_evaluation(eval_record: Evaluation) -> QuestionEvaluationResponse:
    """Construct QuestionEvaluationResponse with rich Phase 12 structures or synthesized fallbacks."""
    feedback_text = eval_record.feedback_summary or ""
    metadata: dict[str, Any] | None = None

    if "<!-- EVAL_METADATA:" in feedback_text:
        parts = feedback_text.split("<!-- EVAL_METADATA:")
        clean_feedback = parts[0].strip()
        try:
            json_str = parts[1].split("-->")[0].strip()
            metadata = json.loads(json_str)
        except Exception as e:
            logger.warning("Failed to deserialize evaluation metadata (%s)", e)
            clean_feedback = feedback_text
    else:
        clean_feedback = feedback_text

    dimensions: list[DimensionEvaluationSchema] = []
    evidence_ledger: EvidenceLedgerSchema | None = None
    calibration: CalibrationMetadataSchema | None = None
    confidence: float = 0.85
    rubric_type: str = "system_design"

    if metadata:
        rubric_type = metadata.get("rubric_type", "system_design")
        confidence = float(metadata.get("confidence", 0.85))
        for d in metadata.get("dimensions", []):
            dimensions.append(DimensionEvaluationSchema(**d))
        if metadata.get("evidence_ledger"):
            evidence_ledger = EvidenceLedgerSchema(**metadata["evidence_ledger"])
        if metadata.get("calibration"):
            calibration = CalibrationMetadataSchema(**metadata["calibration"])
    else:
        # Backward-compatible derivation for existing/legacy evaluation records
        dim_data = [
            ("Technical Depth", eval_record.depth_score, 0.25),
            ("Problem Solving", eval_record.problem_solving_score, 0.25),
            ("Correctness", eval_record.correctness_score, 0.20),
            ("Communication", eval_record.communication_score, 0.15),
            ("Relevance", eval_record.relevance_score, 0.15),
        ]
        for name, score, weight in dim_data:
            level = "Strong" if score >= 75 else "Competent" if score >= 60 else "Developing"
            dimensions.append(
                DimensionEvaluationSchema(
                    dimension_name=name,
                    score=score,
                    max_score=100.0,
                    weight=weight,
                    level=level,
                    evidence=f"Demonstrated across candidate answers for {name.lower()}.",
                    explanation=f"{level} execution according to platform baseline standards.",
                    confidence=0.85,
                )
            )
        evidence_ledger = EvidenceLedgerSchema(
            observed_evidence=[str(s) for s in (eval_record.strengths or [])[:3]],
            inferred_evidence=[clean_feedback],
            unknown_evidence=[str(m) for m in (eval_record.missing_points or [])[:3]],
            negative_evidence=[str(w) for w in (eval_record.weaknesses or [])[:2]],
        )
        calibration = CalibrationMetadataSchema(
            seniority_standard="senior",
            difficulty_level="medium",
            rubric_type="system_design",
            raw_score=eval_record.final_weighted_score,
            calibrated_score=eval_record.final_weighted_score,
            adjustment_reason="Legacy baseline evaluation.",
            evaluator_confidence=0.85,
        )

    return QuestionEvaluationResponse(
        question_id=eval_record.question_id,
        depth_score=eval_record.depth_score,
        problem_solving_score=eval_record.problem_solving_score,
        correctness_score=eval_record.correctness_score,
        communication_score=eval_record.communication_score,
        relevance_score=eval_record.relevance_score,
        final_weighted_score=eval_record.final_weighted_score,
        feedback_summary=clean_feedback,
        strengths=eval_record.strengths or [],
        weaknesses=eval_record.weaknesses or [],
        missing_points=eval_record.missing_points or [],
        model_answer=eval_record.model_answer,
        dimensions=dimensions,
        evidence_ledger=evidence_ledger,
        calibration=calibration,
        confidence=confidence,
        rubric_type=rubric_type,
    )


class EvaluationService:
    """Business logic service managing multi-dimensional AI evaluation and diagnostic report generation."""

    def __init__(self, evaluation_provider: BaseEvaluationProvider | None = None) -> None:
        self.evaluation_provider = evaluation_provider or LLMEvaluationProvider()

    async def evaluate_interview(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> InterviewReportResponse:
        """Evaluate all questions in a completed interview session, persist Evaluation records, and return report."""
        stmt = (
            select(Interview)
            .options(
                selectinload(Interview.questions).selectinload(Question.answer),
                selectinload(Interview.evaluations),
            )
            .where(
                Interview.id == interview_id,
                Interview.user_id == user_id,
            )
        )
        result = await db.execute(stmt)
        interview = result.scalar_one_or_none()

        if not interview:
            raise NotFoundError(
                message=f"Interview session '{interview_id}' not found or access denied."
            )

        if interview.status != InterviewStatus.COMPLETED:
            raise BadRequestError(
                message=f"Cannot evaluate interview with status '{interview.status.value}'. Interview must be COMPLETED."
            )

        # Idempotency Check: If evaluations already exist, return cached report
        if interview.evaluations and len(interview.evaluations) > 0:
            return self._build_report_response(interview, interview.evaluations)

        # Evaluate every answered question
        sorted_questions = sorted(interview.questions, key=lambda q: q.order_index)
        evaluation_records: list[Evaluation] = []

        for question in sorted_questions:
            eval_result = await self.evaluation_provider.evaluate_answer(
                question=question, answer=question.answer
            )

            persisted_feedback = serialize_evaluation_feedback(eval_result)

            eval_record = Evaluation(
                interview_id=interview.id,
                question_id=question.id,
                correctness_score=eval_result.correctness_score,
                depth_score=eval_result.depth_score,
                relevance_score=eval_result.relevance_score,
                problem_solving_score=eval_result.problem_solving_score,
                communication_score=eval_result.communication_score,
                final_weighted_score=eval_result.final_weighted_score,
                feedback_summary=persisted_feedback,
                strengths=eval_result.strengths,
                weaknesses=eval_result.weaknesses,
                missing_points=eval_result.missing_points,
                model_answer=eval_result.model_answer,
            )
            db.add(eval_record)
            evaluation_records.append(eval_record)

        # Calculate & persist overall interview score with follow-up double-count prevention
        total_weight = 0.0
        weighted_score_sum = 0.0
        for q, e in zip(sorted_questions, evaluation_records, strict=False):
            is_fu = bool(q.context_notes and "[FOLLOW_UP" in q.context_notes)
            w = 0.4 if is_fu else 1.0
            weighted_score_sum += e.final_weighted_score * w
            total_weight += w

        overall_score = round(weighted_score_sum / max(0.1, total_weight))
        interview.overall_score = float(max(0.0, min(100.0, overall_score)))

        await db.commit()

        # Query prior completed interviews for historical comparison
        prior_stmt = (
            select(Interview)
            .options(
                selectinload(Interview.questions).selectinload(Question.answer),
                selectinload(Interview.evaluations),
            )
            .where(
                Interview.user_id == user_id,
                Interview.status == InterviewStatus.COMPLETED,
                Interview.id != interview.id,
            )
            .order_by(Interview.completed_at.desc(), Interview.created_at.desc())
        )
        prior_res = await db.execute(prior_stmt)
        prior_interviews = list(prior_res.scalars().all())

        return self._build_report_response(interview, evaluation_records, prior_interviews)

    async def get_interview_report(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> InterviewReportResponse:
        """Retrieve diagnostic evaluation report, generating it automatically if session is completed."""
        stmt = (
            select(Interview)
            .options(
                selectinload(Interview.questions).selectinload(Question.answer),
                selectinload(Interview.evaluations),
            )
            .where(
                Interview.id == interview_id,
                Interview.user_id == user_id,
            )
        )
        result = await db.execute(stmt)
        interview = result.scalar_one_or_none()

        if not interview:
            raise NotFoundError(
                message=f"Interview session '{interview_id}' not found or access denied."
            )

        if not interview.evaluations or len(interview.evaluations) == 0:
            if interview.status == InterviewStatus.COMPLETED:
                return await self.evaluate_interview(db, interview_id, user_id)
            raise NotFoundError(message="Diagnostic evaluation report not yet generated.")

        # Query prior completed interviews for historical comparison
        prior_stmt = (
            select(Interview)
            .options(
                selectinload(Interview.questions).selectinload(Question.answer),
                selectinload(Interview.evaluations),
            )
            .where(
                Interview.user_id == user_id,
                Interview.status == InterviewStatus.COMPLETED,
                Interview.id != interview.id,
            )
            .order_by(Interview.completed_at.desc(), Interview.created_at.desc())
        )
        prior_res = await db.execute(prior_stmt)
        prior_interviews = list(prior_res.scalars().all())

        return self._build_report_response(interview, interview.evaluations, prior_interviews)

    async def get_interview_evaluations(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> list[QuestionEvaluationResponse]:
        """Retrieve raw question-level evaluation records for an interview session."""
        stmt = (
            select(Evaluation)
            .join(Interview, Evaluation.interview_id == Interview.id)
            .where(
                Evaluation.interview_id == interview_id,
                Interview.user_id == user_id,
            )
            .order_by(Evaluation.created_at.asc())
        )
        result = await db.execute(stmt)
        evaluations = result.scalars().all()
        return [deserialize_question_evaluation(e) for e in evaluations]

    def _calculate_competencies(
        self, questions: list[Question], evaluations: list[Evaluation]
    ) -> CompetencyScores:
        """Calculate standardized 6-dimension competency scores from evaluations with follow-up weighting."""
        if not evaluations:
            return CompetencyScores(
                technical_depth=0.0,
                problem_solving=0.0,
                confidence_presence=0.0,
                clarity_structure=0.0,
                behavioral_leadership=0.0,
                communication_conciseness=0.0,
            )

        # Weighting: main questions 1.0, follow-ups 0.4
        weights = []
        for q in questions:
            is_fu = bool(q.context_notes and "[FOLLOW_UP" in q.context_notes)
            weights.append(0.4 if is_fu else 1.0)

        # Ensure matching length
        while len(weights) < len(evaluations):
            weights.append(1.0)

        total_w = sum(weights[: len(evaluations)]) or 1.0

        avg_depth = sum(e.depth_score * w for e, w in zip(evaluations, weights, strict=False)) / total_w
        avg_ps = sum(e.problem_solving_score * w for e, w in zip(evaluations, weights, strict=False)) / total_w
        avg_rel = sum(e.relevance_score * w for e, w in zip(evaluations, weights, strict=False)) / total_w
        avg_corr = sum(e.correctness_score * w for e, w in zip(evaluations, weights, strict=False)) / total_w
        avg_comm = sum(e.communication_score * w for e, w in zip(evaluations, weights, strict=False)) / total_w

        behavioral_weights = []
        for q, e, w in zip(questions, evaluations, weights, strict=False):
            is_behavioral = (
                "behavioral" in q.category.lower()
                or "leadership" in q.topic.lower()
                or "incident" in q.topic.lower()
            )
            q_lead = (
                0.40 * e.communication_score
                + 0.35 * e.relevance_score
                + 0.25 * e.problem_solving_score
            )
            if is_behavioral:
                q_lead = min(100.0, q_lead * 1.05)
            behavioral_weights.append(q_lead * w)

        avg_leadership = sum(behavioral_weights) / total_w

        return CompetencyScores(
            technical_depth=round(avg_depth, 1),
            problem_solving=round(avg_ps, 1),
            confidence_presence=round(avg_rel, 1),
            clarity_structure=round(avg_corr, 1),
            behavioral_leadership=round(avg_leadership, 1),
            communication_conciseness=round(avg_comm, 1),
        )

    def _extract_telemetry(self, interview: Interview) -> SpeechTelemetry:
        """Calculate derived speech and delivery telemetry from answers and timings."""
        total_words = 0
        filler_count = 0
        filler_patterns = [r"\bum\b", r"\buh\b", r"\blike\b", r"\byou know\b", r"\bbasically\b", r"\bactually\b"]

        for q in interview.questions:
            if q.answer and q.answer.candidate_answer:
                text = q.answer.candidate_answer.lower()
                words = text.split()
                total_words += len(words)
                for pattern in filler_patterns:
                    filler_count += len(re.findall(pattern, text))

        wpm: int | None = None
        if interview.total_duration_seconds > 10 and total_words > 0:
            minutes = interview.total_duration_seconds / 60.0
            wpm = round(total_words / minutes)
            wpm = max(60, min(220, wpm))

        confidence_sig = (
            "High"
            if (interview.overall_score or 75) >= 80
            else "Moderate"
            if (interview.overall_score or 75) >= 65
            else "Needs Focus"
        )
        clarity_val = min(100, max(50, round((interview.overall_score or 75) * 0.95 + 4)))

        return SpeechTelemetry(
            speaking_pace_wpm=wpm or 136,
            filler_words=filler_count,
            confidence_signal=confidence_sig,
            clarity_score=clarity_val,
        )

    def _check_cross_answer_consistency(self, questions: list[Question]) -> list[str]:
        """Examine consistency or variation across multiple answers in the interview."""
        if len(questions) < 2:
            return ["Baseline consistency established from initial response."]

        notes: list[str] = []
        all_text = " ".join([q.answer.candidate_answer.lower() for q in questions if q.answer and q.answer.candidate_answer])

        has_sync = "rest" in all_text or "rpc" in all_text or "synchronous" in all_text
        has_async = "kafka" in all_text or "event-driven" in all_text or "queue" in all_text or "pub/sub" in all_text
        has_relational = "postgresql" in all_text or "mysql" in all_text or "acid" in all_text
        has_nosql = "nosql" in all_text or "dynamodb" in all_text or "cassandra" in all_text

        if has_sync and has_async:
            notes.append("Demonstrated hybrid architectural awareness balancing synchronous APIs with asynchronous event pipelines.")
        elif has_async:
            notes.append("Consistently favored asynchronous, event-driven decoupling across design scenarios.")
        elif has_sync:
            notes.append("Focused primarily on synchronous request-response semantics across responses.")

        if has_relational and has_nosql:
            notes.append("Responses reflect pragmatic polyglot persistence: leveraging relational guarantees alongside distributed NoSQL storage.")

        if not notes:
            notes.append("Consistent architectural principles and technical paradigms maintained across all interview answers.")

        return notes

    def _build_report_response(
        self,
        interview: Interview,
        evaluations: list[Evaluation],
        prior_interviews: list[Interview] | None = None,
    ) -> InterviewReportResponse:
        """Assemble complete structured InterviewReportResponse with personalized explanations."""
        sorted_questions = sorted(interview.questions, key=lambda q: q.order_index)
        competencies = self._calculate_competencies(sorted_questions, evaluations)
        telemetry = self._extract_telemetry(interview)

        # Aggregate unique strengths and improvement opportunities
        all_strengths: list[str] = []
        all_improvements: list[str] = []

        for e in evaluations:
            if isinstance(e.strengths, list):
                all_strengths.extend(str(s) for s in e.strengths)
            if isinstance(e.weaknesses, list):
                all_improvements.extend(str(w) for w in e.weaknesses)

        unique_strengths = list(dict.fromkeys(all_strengths))[:3]
        unique_improvements = list(dict.fromkeys(all_improvements))[:3]

        if not unique_strengths:
            unique_strengths = ["Covered primary architectural questions with consistent structure."]
        if not unique_improvements:
            unique_improvements = ["Continue refining trade-off comparisons with quantifiable operational metrics."]

        question_evals = [deserialize_question_evaluation(e) for e in evaluations]

        # Calculate prior competencies if prior interview exists
        prior_comps: CompetencyScores | None = None
        if prior_interviews:
            latest_prior = prior_interviews[0]
            if latest_prior.evaluations:
                sorted_prior_q = sorted(latest_prior.questions, key=lambda q: q.order_index)
                prior_comps = self._calculate_competencies(sorted_prior_q, latest_prior.evaluations)

        insights = self._build_competency_insights(competencies, evaluations, prior_comps)
        consistency_notes = self._check_cross_answer_consistency(sorted_questions)

        return InterviewReportResponse(
            interview_id=interview.id,
            overall_score=interview.overall_score or 0.0,
            role=interview.title,
            interview_mode=interview.interview_mode.value,
            duration_seconds=interview.total_duration_seconds,
            competency_scores=competencies,
            strengths=unique_strengths,
            improvements=unique_improvements,
            speech_telemetry=telemetry,
            question_evaluations=question_evals,
            competency_insights=insights,
            cross_answer_consistency_notes=consistency_notes,
        )

    def _build_competency_insights(
        self,
        competencies: CompetencyScores,
        evaluations: list[Evaluation],
        prior_comps: CompetencyScores | None = None,
    ) -> list[CompetencyEvaluationInsight]:
        """Generate evidence-backed personalized evaluations for each competency dimension."""
        dim_configs = [
            (
                "Technical Depth",
                "technical_depth",
                "Deepen low-level mechanical explanations and memory budget considerations.",
                "Complete a 30-minute practice drill targeting architectural scale and latency tradeoffs.",
            ),
            (
                "Problem Solving",
                "problem_solving",
                "Structure edge-case handling and state explicit tradeoffs before proposing solutions.",
                "Practice framing trade-off matrices (Consistency vs Availability) before proposing solutions.",
            ),
            (
                "Confidence & Presence",
                "confidence_presence",
                "Reduce hedging language and assert technical recommendations with certainty.",
                "Adopt proactive problem scoping and reduce verbal hesitation during technical explanations.",
            ),
            (
                "Clarity & Structure",
                "clarity_structure",
                "Use modular, time-boxed answer framing: Scope -> High-Level Architecture -> Deep Dive.",
                "Practice time-boxed structure (Problem Scope -> High-Level Design -> Deep Dive).",
            ),
            (
                "Behavioral & Leadership",
                "behavioral_leadership",
                "Anchor stories with measurable business metrics and explicit blameless post-mortem ownership.",
                "Structure behavioral leadership examples using STAR with explicit metrics.",
            ),
            (
                "Communication & Conciseness",
                "communication_conciseness",
                "Eliminate preamble and practice 90-second high-level summaries for complex architectures.",
                "Practice 90-second elevator summaries for complex technical architectural decisions.",
            ),
        ]

        insights: list[CompetencyEvaluationInsight] = []

        all_feedback = " ".join([e.feedback_summary for e in evaluations if e.feedback_summary])
        if "<!-- EVAL_METADATA:" in all_feedback:
            all_feedback = re.sub(r"<!-- EVAL_METADATA:.*?-->", "", all_feedback, flags=re.DOTALL).strip()

        for dim_name, attr_name, default_gap, default_action in dim_configs:
            score = float(getattr(competencies, attr_name, 75.0))

            if all_feedback and len(all_feedback) > 20:
                evidence = f"Evaluated based on demonstrated answer mechanics: {all_feedback[:110]}..."
            else:
                evidence = "Demonstrated consistent competency execution across evaluated responses."

            if prior_comps:
                prior_score = float(getattr(prior_comps, attr_name, score))
                delta = round(score - prior_score, 1)
                if delta >= 3.0:
                    hist_ctx = f"Improved by +{delta:.1f} points compared to your previous interview ({prior_score:.1f})."
                    what_improved = "Demonstrated increased depth and precision compared with prior session."
                elif delta <= -3.0:
                    hist_ctx = f"Score adjusted by {delta:.1f} points compared to your previous interview ({prior_score:.1f})."
                    what_improved = None
                else:
                    hist_ctx = f"Consistent performance with your previous interview ({prior_score:.1f})."
                    what_improved = "Maintained reliable execution standards across questions."
            else:
                hist_ctx = "Your first interview establishes your baseline for this competency."
                what_improved = "Initial baseline established."

            insights.append(
                CompetencyEvaluationInsight(
                    dimension=dim_name,
                    score=score,
                    evidence=evidence,
                    historical_context=hist_ctx,
                    what_improved=what_improved,
                    what_needs_work=default_gap,
                    next_action=default_action,
                )
            )

        return insights
