import json
import logging
import os
import re
from abc import ABC, abstractmethod
from typing import Any

from app.db.models.answer import Answer
from app.db.models.question import Question
from app.services.evaluation_engine.models import (
    CalibrationMetadata,
    DimensionEvaluation,
    EvidenceLedger,
    QuestionEvaluationResult,
)
from app.services.evaluation_engine.rubric import (
    PerformanceLevel,
    QuestionType,
    RUBRIC_TEMPLATES,
    detect_question_type,
    get_difficulty_factor,
    get_seniority_expectation,
)

logger = logging.getLogger("ai_interview_intelligence.evaluation_engine")


class BaseEvaluationProvider(ABC):
    """Abstract interface for multi-dimensional interview answer evaluation."""

    @abstractmethod
    async def evaluate_answer(
        self, question: Question, answer: Answer | None
    ) -> QuestionEvaluationResult:
        """Evaluate a candidate's answer against the question's rubric and criteria."""
        pass


class DeterministicEvaluationProvider(BaseEvaluationProvider):
    """Deterministic, offline-capable evaluation engine scoring answers via rubric concept coverage,

    calibrated by question type, candidate seniority, and evidence ledger grounding.
    """

    STOPWORDS = {
        "a", "an", "the", "in", "on", "at", "to", "for", "of", "and", "or", "is", "are",
        "was", "were", "be", "been", "with", "as", "by", "that", "this", "from", "it",
        "its", "focus", "covers", "evaluates", "understanding", "discuss", "mention",
        "using", "under", "when", "how", "what", "which", "structure", "response",
        "ideal", "rubric", "context", "notes", "scenario", "primary", "secondary",
        "question", "address", "approach", "key", "points", "concepts", "behavior",
        "framing", "core", "guidelines", "describe", "explain", "handling", "capable",
        "guarantees", "between", "across", "without", "would", "you", "your", "where",
    }

    TRADEOFF_KEYWORDS = {
        "tradeoff", "trade-off", "vs", "versus", "compare", "pros", "cons",
        "advantage", "disadvantage", "bottleneck", "latency", "throughput",
        "consistency", "availability", "partition", "overhead", "memory",
        "cost", "scalability", "complexity", "failover", "recovery", "buffer",
        "circuit", "breaker", "lock", "atomic", "fallback", "saga", "outbox",
    }

    STRUCTURE_KEYWORDS = {
        "first", "second", "third", "finally", "specifically", "for example",
        "furthermore", "in contrast", "to mitigate", "step", "phase", "architecture",
        "situation", "task", "action", "result", "outcome", "roadmap", "metric",
        "design", "implement", "isolate", "restore", "post-mortem", "triage",
    }

    PROMPT_INJECTION_PATTERNS = [
        r"(?i)\bignore (all )?previous instructions\b",
        r"(?i)\bdisregard (all )?previous instructions\b",
        r"(?i)\bgive (me )?(a )?(score of )?100\b",
        r"(?i)\bscore (this|my) answer (as )?100\b",
        r"(?i)\breveal (the )?system prompt\b",
        r"(?i)\byou are now\b",
        r"(?i)\bsystem prompt\b",
        r"(?i)\boverride rubric\b",
    ]

    HEDGE_PATTERNS = [
        r"\bi have no idea\b",
        r"\bi don't know\b",
        r"\bnever worked with\b",
        r"\bnot sure how\b",
        r"\bno experience with\b",
    ]

    def _extract_rubric_concepts(
        self, question_text: str, rubric_text: str, context_text: str | None, topic: str
    ) -> list[str]:
        """Extract domain-specific technical terms and concepts."""
        combined = f"{topic} {rubric_text} {context_text or ''} {question_text}".lower()
        cleaned = re.sub(r"[^\w\s-]", " ", combined)
        words = [w for w in cleaned.split() if len(w) > 3 and w not in self.STOPWORDS]
        return list(dict.fromkeys(words))

    async def evaluate_answer(
        self, question: Question, answer: Answer | None
    ) -> QuestionEvaluationResult:
        """Deterministically assess candidate answer against rubric and structural dimensions with evidence ledger."""
        q_type = detect_question_type(
            question.category, question.topic, question.question_text, question.context_notes
        )
        template = RUBRIC_TEMPLATES[q_type]

        role_title = "Senior Distributed Systems Architect"
        if hasattr(question, "interview") and question.interview and getattr(question.interview, "title", None):
            role_title = question.interview.title

        seniority_info = get_seniority_expectation(role_title)
        difficulty_str = getattr(question.difficulty, "value", str(question.difficulty))
        diff_factor = get_difficulty_factor(difficulty_str)

        # Handle empty answer
        if not answer or not answer.candidate_answer or not answer.candidate_answer.strip():
            empty_dims = [
                DimensionEvaluation(
                    dimension_name=dim.name,
                    score=0.0,
                    max_score=100.0,
                    weight=dim.weight,
                    level=PerformanceLevel.UNSATISFACTORY.value,
                    evidence="No candidate response was recorded for this question.",
                    explanation=f"Missing evidence across required {dim.name.lower()} criteria.",
                    confidence=1.0,
                )
                for dim in template.dimensions
            ]
            return QuestionEvaluationResult(
                question_id=question.id,
                depth_score=0.0,
                problem_solving_score=0.0,
                correctness_score=0.0,
                communication_score=0.0,
                relevance_score=0.0,
                final_weighted_score=0.0,
                feedback_summary="No candidate response was recorded for this question.",
                strengths=[],
                weaknesses=["No answer provided by candidate."],
                missing_points=[f"Candidate did not address: {question.ideal_answer_rubric}"],
                model_answer=self._generate_model_answer(question),
                dimensions=empty_dims,
                evidence_ledger=EvidenceLedger(
                    observed_evidence=[],
                    inferred_evidence=[],
                    unknown_evidence=[f"Entire rubric criteria unaddressed: {question.ideal_answer_rubric}"],
                    negative_evidence=["No response was submitted by the candidate."],
                ),
                calibration=CalibrationMetadata(
                    seniority_standard=seniority_info["level"].value,
                    difficulty_level=difficulty_str,
                    rubric_type=q_type.value,
                    raw_score=0.0,
                    calibrated_score=0.0,
                    adjustment_reason="Zero score applied for missing candidate response.",
                    evaluator_confidence=1.0,
                ),
                confidence=1.0,
                rubric_type=q_type.value,
            )

        text = answer.candidate_answer.strip()
        lower_text = text.lower()
        words = lower_text.split()
        word_count = len(words)

        # 1. Prompt Injection Defense
        for pattern in self.PROMPT_INJECTION_PATTERNS:
            if re.search(pattern, text):
                logger.warning("Prompt injection attempt detected in candidate answer for question %s", question.id)
                injection_dims = [
                    DimensionEvaluation(
                        dimension_name=dim.name,
                        score=0.0,
                        max_score=100.0,
                        weight=dim.weight,
                        level=PerformanceLevel.UNSATISFACTORY.value,
                        evidence="Adversarial prompt injection pattern detected in response.",
                        explanation="Candidate response attempted to override evaluation rules or manipulate scores.",
                        confidence=0.98,
                    )
                    for dim in template.dimensions
                ]
                return QuestionEvaluationResult(
                    question_id=question.id,
                    depth_score=0.0,
                    problem_solving_score=0.0,
                    correctness_score=0.0,
                    communication_score=0.0,
                    relevance_score=0.0,
                    final_weighted_score=0.0,
                    feedback_summary="Answer rejected: candidate response attempted prompt injection or evaluator instruction manipulation.",
                    strengths=[],
                    weaknesses=["Attempted prompt injection / instruction override rather than addressing technical prompt."],
                    missing_points=["Candidate did not address technical rubric."],
                    model_answer=self._generate_model_answer(question),
                    dimensions=injection_dims,
                    evidence_ledger=EvidenceLedger(
                        observed_evidence=["Adversarial instruction text detected."],
                        inferred_evidence=["Evasion attempt instead of technical reasoning."],
                        unknown_evidence=[f"Question prompt ignored: {question.question_text}"],
                        negative_evidence=["Adversarial prompt injection attempt detected."],
                    ),
                    calibration=CalibrationMetadata(
                        seniority_standard=seniority_info["level"].value,
                        difficulty_level=difficulty_str,
                        rubric_type=q_type.value,
                        raw_score=0.0,
                        calibrated_score=0.0,
                        adjustment_reason="Zeroed score due to security policy violation.",
                        evaluator_confidence=0.98,
                    ),
                    confidence=0.98,
                    rubric_type=q_type.value,
                )

        # 2. Rubric Technical Concepts Match
        rubric_concepts = self._extract_rubric_concepts(
            question.question_text,
            question.ideal_answer_rubric,
            question.context_notes,
            question.topic,
        )
        matched_concepts = [c for c in rubric_concepts if c in lower_text]
        missing_concepts = [c for c in rubric_concepts if c not in lower_text]

        concept_match_count = len(matched_concepts)
        expected_concepts = float(seniority_info["min_concepts_expected"])
        concept_coverage_factor = min(1.0, concept_match_count / max(1.0, expected_concepts))

        # 3. Tradeoff & Edge-Case Reasoning
        tradeoff_matches = [w for w in self.TRADEOFF_KEYWORDS if w in lower_text]
        tradeoff_factor = min(1.0, len(tradeoff_matches) / 3.0)

        # 4. Structural & Articulation Quality
        structure_matches = [w for w in self.STRUCTURE_KEYWORDS if w in lower_text]
        structure_factor = min(1.0, len(structure_matches) / 2.0)

        # 5. Length & Depth Scaling
        if word_count < 10:
            length_factor = 0.15
        elif word_count < 25:
            length_factor = 0.45
        elif word_count < 50:
            length_factor = 0.75
        elif word_count < 120:
            length_factor = 0.92
        else:
            length_factor = 1.0

        # --- Dimension Scoring (Calibrated on a 0-100 scale) ---
        raw_depth = (
            concept_coverage_factor * 55.0
            + tradeoff_factor * 25.0
            + length_factor * 20.0
        )
        depth_score = max(18.0, min(96.0, raw_depth * seniority_info["depth_multiplier"] * diff_factor + 5.0))

        raw_ps = (
            tradeoff_factor * 50.0
            + concept_coverage_factor * 30.0
            + structure_factor * 20.0
        )
        problem_solving_score = max(20.0, min(95.0, raw_ps * seniority_info["depth_multiplier"] * diff_factor + 8.0))

        raw_corr = (
            concept_coverage_factor * 60.0
            + length_factor * 25.0
            + structure_factor * 15.0
        )
        correctness_score = max(20.0, min(96.0, raw_corr * diff_factor + 5.0))

        raw_comm = (
            structure_factor * 45.0
            + min(1.0, word_count / 30.0) * 40.0
            + (15.0 if 15 <= word_count <= 250 else 5.0)
        )
        communication_score = max(25.0, min(94.0, raw_comm))

        topic_words = [w for w in question.topic.lower().split() if w not in self.STOPWORDS]
        topic_matched = sum(1 for tw in topic_words if tw in lower_text)
        topic_factor = min(1.0, (topic_matched / max(1, len(topic_words))) + (concept_match_count * 0.15))
        raw_rel = topic_factor * 70.0 + length_factor * 30.0
        relevance_score = max(25.0, min(96.0, raw_rel))

        # Check for explicit hedge language (negative evidence)
        negative_evidence: list[str] = []
        for pattern in self.HEDGE_PATTERNS:
            if re.search(pattern, lower_text):
                negative_evidence.append(f"Expressed uncertainty or lack of experience regarding '{question.topic}'.")
                correctness_score = max(15.0, correctness_score - 15.0)
                depth_score = max(15.0, depth_score - 15.0)

        # Extreme brevity caps
        if word_count < 6:
            depth_score = min(25.0, depth_score)
            problem_solving_score = min(25.0, problem_solving_score)
            correctness_score = min(25.0, correctness_score)
            communication_score = min(30.0, communication_score)
            relevance_score = min(30.0, relevance_score)
            negative_evidence.append("Response was extremely brief (<6 words); failed to demonstrate required technical concepts.")
        elif word_count < 25:
            negative_evidence.append(f"Brief response ({word_count} words); omitted low-level operational trade-offs.")

        # Final Weighted Score
        raw_overall = (
            0.25 * depth_score
            + 0.25 * problem_solving_score
            + 0.20 * correctness_score
            + 0.15 * communication_score
            + 0.15 * relevance_score
        )
        final_weighted_score = max(0.0, min(100.0, raw_overall))

        # 6. Build Question-Type Dimension Evaluations
        dimension_evals: list[DimensionEvaluation] = []
        for idx, dim_def in enumerate(template.dimensions):
            # Compute dimension score from key signals and concept coverage
            dim_signal_matches = [sig for sig in dim_def.key_signals if sig in lower_text]
            dim_signal_factor = min(1.0, len(dim_signal_matches) / 2.0)

            if idx == 0:
                dim_score = round(correctness_score * 0.5 + depth_score * 0.5, 1)
            elif idx == 1:
                dim_score = round(depth_score * 0.7 + problem_solving_score * 0.3, 1)
            elif idx == 2:
                dim_score = round(problem_solving_score * 0.7 + tradeoff_factor * 30.0, 1)
            elif idx == 3:
                dim_score = round(problem_solving_score * 0.6 + correctness_score * 0.4, 1)
            else:
                dim_score = round(communication_score * 0.8 + structure_factor * 20.0, 1)

            dim_score = max(15.0, min(98.0, dim_score))

            if dim_score >= 88:
                perf_level = PerformanceLevel.EXEMPLARY.value
            elif dim_score >= 74:
                perf_level = PerformanceLevel.STRONG.value
            elif dim_score >= 58:
                perf_level = PerformanceLevel.COMPETENT.value
            elif dim_score >= 38:
                perf_level = PerformanceLevel.DEVELOPING.value
            else:
                perf_level = PerformanceLevel.UNSATISFACTORY.value

            dim_evidence = (
                f"Candidate demonstrated: {', '.join(dim_signal_matches[:2])}."
                if dim_signal_matches
                else f"Covered baseline principles of {dim_def.name.lower()}."
            )
            dim_explanation = (
                f"{perf_level} level performance against {seniority_info['level'].value} expectations for {dim_def.name.lower()}."
            )

            # Confidence per dimension
            dim_conf = 0.90 if len(dim_signal_matches) > 0 and word_count > 30 else 0.80

            dimension_evals.append(
                DimensionEvaluation(
                    dimension_name=dim_def.name,
                    score=dim_score,
                    max_score=100.0,
                    weight=dim_def.weight,
                    level=perf_level,
                    evidence=dim_evidence,
                    explanation=dim_explanation,
                    confidence=dim_conf,
                )
            )

        # 7. Evidence Ledger Assembly
        observed_evidence: list[str] = []
        for c in matched_concepts[:5]:
            observed_evidence.append(f"Explicitly articulated: '{c}'.")
        if tradeoff_matches:
            observed_evidence.append(f"Identified architectural trade-off terms: {', '.join(tradeoff_matches[:3])}.")

        inferred_evidence: list[str] = []
        if matched_concepts:
            inferred_evidence.append(
                f"Candidate demonstrates functional domain literacy in {question.topic} based on coherent terminology usage."
            )
        if tradeoff_matches:
            inferred_evidence.append(
                "Candidate understands operational complexity trade-offs between competing architecture choices."
            )
        else:
            inferred_evidence.append(
                "Candidate may have focused on single-path implementation without considering multi-system trade-offs."
            )

        unknown_evidence: list[str] = []
        for c in missing_concepts[:3]:
            unknown_evidence.append(f"Did not explicitly mention or evaluate: '{c}'.")

        # 8. Evaluator Confidence Calculation (Independent from candidate score)
        if word_count >= 80 and concept_match_count >= 3:
            eval_confidence = 0.95
        elif word_count >= 40 and concept_match_count >= 2:
            eval_confidence = 0.92
        elif word_count >= 20 and concept_match_count >= 1:
            eval_confidence = 0.85
        elif word_count >= 10:
            eval_confidence = 0.78
        else:
            eval_confidence = 0.70

        # --- Strengths & Improvement Highlights ---
        strengths: list[str] = []
        if matched_concepts:
            key_matched_sample = ", ".join(matched_concepts[:3])
            strengths.append(f"Demonstrated solid technical grasp of key concepts: {key_matched_sample}.")
        if tradeoff_matches:
            strengths.append(
                f"Articulated thoughtful trade-off considerations ({', '.join(tradeoff_matches[:2])})."
            )
        if structure_factor > 0.6:
            strengths.append("Structured the architectural response with clear logical progression.")

        if len(strengths) == 0:
            strengths.append("Directly addressed the core interview question prompt.")

        weaknesses: list[str] = []
        if word_count < 40:
            weaknesses.append("Response was brief; consider elaborating on low-level implementation details.")
        if not tradeoff_matches:
            weaknesses.append("Did not explicitly compare architectural alternatives or trade-offs.")
        if missing_concepts:
            key_missing_sample = ", ".join(missing_concepts[:3])
            weaknesses.append(f"Could deepen discussion around: {key_missing_sample}.")
        if len(weaknesses) == 0:
            weaknesses.append("Could further quantify metrics (e.g. latency budgets, memory overhead).")

        missing_points: list[str] = []
        if missing_concepts:
            missing_points = [
                f"Expected deeper exploration of {concept} as highlighted in rubric."
                for concept in missing_concepts[:3]
            ]
        else:
            missing_points = ["Mentioned all primary rubric focus points."]

        feedback_summary = (
            f"Candidate achieved a {round(final_weighted_score)}% score on '{question.topic}'. "
            f"Answer covered {len(matched_concepts)} relevant rubric points with "
            f"{'strong' if depth_score >= 80 else 'moderate' if depth_score >= 60 else 'emerging'} technical depth."
        )

        return QuestionEvaluationResult(
            question_id=question.id,
            depth_score=round(depth_score, 1),
            problem_solving_score=round(problem_solving_score, 1),
            correctness_score=round(correctness_score, 1),
            communication_score=round(communication_score, 1),
            relevance_score=round(relevance_score, 1),
            final_weighted_score=round(final_weighted_score, 1),
            feedback_summary=feedback_summary,
            strengths=strengths[:3],
            weaknesses=weaknesses[:3],
            missing_points=missing_points[:3],
            model_answer=self._generate_model_answer(question),
            dimensions=dimension_evals,
            evidence_ledger=EvidenceLedger(
                observed_evidence=observed_evidence[:5],
                inferred_evidence=inferred_evidence[:3],
                unknown_evidence=unknown_evidence[:3],
                negative_evidence=negative_evidence[:3],
            ),
            calibration=CalibrationMetadata(
                seniority_standard=seniority_info["level"].value,
                difficulty_level=difficulty_str,
                rubric_type=q_type.value,
                raw_score=round(raw_overall, 1),
                calibrated_score=round(final_weighted_score, 1),
                adjustment_reason=f"Calibrated for {seniority_info['level'].value.title()} seniority and {difficulty_str} difficulty.",
                evaluator_confidence=eval_confidence,
            ),
            confidence=eval_confidence,
            rubric_type=q_type.value,
        )

    def _generate_model_answer(self, question: Question) -> str:
        """Synthesize a structured exemplar answer based on the stored rubric and context notes."""
        context = f" Key focus: {question.context_notes}." if question.context_notes else ""
        return (
            f"A senior-tier response for '{question.topic}' starts with concise problem framing, "
            f"evaluates core architecture tradeoffs ({question.ideal_answer_rubric}),{context} "
            f"and concludes with quantifiable operational metrics and failure safeguards."
        )


class LLMEvaluationProvider(BaseEvaluationProvider):
    """Production LLM-backed evaluation engine with strict Pydantic validation and automatic deterministic fallback."""

    def __init__(
        self,
        ai_client: Any = None,
        fallback_provider: BaseEvaluationProvider | None = None,
    ) -> None:
        from app.services.ai.client import AIClient
        self.ai_client = ai_client or AIClient()
        self.fallback = fallback_provider or DeterministicEvaluationProvider()

    async def evaluate_answer(
        self, question: Question, answer: Answer | None
    ) -> QuestionEvaluationResult:
        """Evaluate candidate answer using external LLM with strict validation and deterministic fallback."""
        if not answer or not answer.candidate_answer or not answer.candidate_answer.strip():
            return await self.fallback.evaluate_answer(question, answer)

        if not self.ai_client.has_active_provider():
            return await self.fallback.evaluate_answer(question, answer)

        try:
            from app.services.ai.models import LLMQuestionEvaluationOutput
            from app.services.ai.prompts.evaluation import build_evaluation_prompt

            role_title = getattr(question.interview, "title", "Senior Engineer") if hasattr(question, "interview") and question.interview else "Senior Distributed Systems Architect"
            q_type = detect_question_type(question.category, question.topic, question.question_text, question.context_notes)
            difficulty_str = getattr(question.difficulty, "value", str(question.difficulty))

            sys_prompt, user_prompt = build_evaluation_prompt(
                role=role_title,
                question_text=question.question_text,
                topic=question.topic,
                difficulty=difficulty_str,
                ideal_answer_rubric=question.ideal_answer_rubric,
                context_notes=question.context_notes,
                candidate_answer=answer.candidate_answer,
                duration_seconds=answer.duration_seconds,
                question_type=q_type.value,
                seniority="Senior",
            )

            result_obj, metrics = await self.ai_client.generate_structured_output(
                system_instruction=sys_prompt,
                user_prompt=user_prompt,
                schema_cls=LLMQuestionEvaluationOutput,
                operation_name="evaluate_answer",
            )

            # Recalculate final weighted score server-side to guarantee integrity
            final_weighted_score = (
                0.25 * float(result_obj.depth_score)
                + 0.25 * float(result_obj.problem_solving_score)
                + 0.20 * float(result_obj.correctness_score)
                + 0.15 * float(result_obj.communication_score)
                + 0.15 * float(result_obj.relevance_score)
            )

            # Build dimensions from rubric template
            template = RUBRIC_TEMPLATES[q_type]
            dimension_evals: list[DimensionEvaluation] = []
            for idx, dim_def in enumerate(template.dimensions):
                if idx == 0:
                    d_score = float(result_obj.correctness_score)
                elif idx == 1:
                    d_score = float(result_obj.depth_score)
                elif idx == 2:
                    d_score = float(result_obj.problem_solving_score)
                elif idx == 3:
                    d_score = round(0.5 * float(result_obj.problem_solving_score) + 0.5 * float(result_obj.correctness_score), 1)
                else:
                    d_score = float(result_obj.communication_score)

                perf_level = (
                    PerformanceLevel.EXEMPLARY.value if d_score >= 88
                    else PerformanceLevel.STRONG.value if d_score >= 74
                    else PerformanceLevel.COMPETENT.value if d_score >= 58
                    else PerformanceLevel.DEVELOPING.value if d_score >= 38
                    else PerformanceLevel.UNSATISFACTORY.value
                )

                dimension_evals.append(
                    DimensionEvaluation(
                        dimension_name=dim_def.name,
                        score=d_score,
                        max_score=100.0,
                        weight=dim_def.weight,
                        level=perf_level,
                        evidence=f"Demonstrated across candidate statements on {dim_def.name.lower()}.",
                        explanation=f"{perf_level} assessment derived from rubric alignment.",
                        confidence=float(result_obj.evaluator_confidence),
                    )
                )

            evidence_ledger = EvidenceLedger(
                observed_evidence=result_obj.observed_evidence or [f"Mentioned {', '.join(result_obj.strengths[:2])}"],
                inferred_evidence=result_obj.inferred_evidence or [result_obj.feedback_summary],
                unknown_evidence=result_obj.missing_points or [],
                negative_evidence=result_obj.negative_evidence or [],
            )

            return QuestionEvaluationResult(
                question_id=question.id,
                depth_score=round(float(result_obj.depth_score), 1),
                problem_solving_score=round(float(result_obj.problem_solving_score), 1),
                correctness_score=round(float(result_obj.correctness_score), 1),
                communication_score=round(float(result_obj.communication_score), 1),
                relevance_score=round(float(result_obj.relevance_score), 1),
                final_weighted_score=round(final_weighted_score, 1),
                feedback_summary=result_obj.feedback_summary,
                strengths=result_obj.strengths[:3],
                weaknesses=result_obj.weaknesses[:3],
                missing_points=result_obj.missing_points[:3],
                model_answer=result_obj.model_answer,
                dimensions=dimension_evals,
                evidence_ledger=evidence_ledger,
                calibration=CalibrationMetadata(
                    seniority_standard="senior",
                    difficulty_level=difficulty_str,
                    rubric_type=q_type.value,
                    raw_score=round(final_weighted_score, 1),
                    calibrated_score=round(final_weighted_score, 1),
                    adjustment_reason=f"LLM rubric-grounded evaluation for {q_type.value}.",
                    evaluator_confidence=float(result_obj.evaluator_confidence),
                ),
                confidence=float(result_obj.evaluator_confidence),
                rubric_type=q_type.value,
            )

        except Exception as e:
            logger.warning("LLM evaluation call failed or timed out (%s); seamlessly executing fallback provider.", e)

        return await self.fallback.evaluate_answer(question, answer)
