import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DimensionEvaluationSchema(BaseModel):
    """Evaluated score, evidence, and qualitative assessment for a single rubric dimension."""

    dimension_name: str = Field(..., description="Rubric dimension title")
    score: float = Field(..., ge=0.0, le=100.0, description="Evaluated score (0-100)")
    max_score: float = Field(default=100.0, description="Maximum possible score")
    weight: float = Field(default=0.20, ge=0.0, le=1.0, description="Dimension weight in rubric")
    level: str = Field(default="Competent", description="Performance level tier")
    evidence: str = Field(default="", description="Specific observed evidence supporting score")
    explanation: str = Field(default="", description="Explanation of evaluation rationale")
    confidence: float = Field(default=0.85, ge=0.0, le=1.0, description="Evaluator certainty score (0-1)")

    model_config = ConfigDict(from_attributes=True)


class EvidenceLedgerSchema(BaseModel):
    """Structured breakdown separating observed candidate evidence from deductions and missing points."""

    observed_evidence: list[str] = Field(
        default_factory=list, description="Verifiable facts and concepts directly articulated by candidate"
    )
    inferred_evidence: list[str] = Field(
        default_factory=list, description="Reasonable technical deductions drawn by evaluator"
    )
    unknown_evidence: list[str] = Field(
        default_factory=list, description="Unmentioned rubric concepts that could not be determined"
    )
    negative_evidence: list[str] = Field(
        default_factory=list, description="Incorrect technical claims, ignored constraints, or contradictions"
    )

    model_config = ConfigDict(from_attributes=True)


class CalibrationMetadataSchema(BaseModel):
    """Seniority, difficulty, and confidence normalization details."""

    seniority_standard: str = Field(default="senior", description="Target seniority tier")
    difficulty_level: str = Field(default="medium", description="Question difficulty")
    rubric_type: str = Field(default="system_design", description="Applied question-type rubric")
    raw_score: float = Field(default=75.0, description="Raw uncalibrated score")
    calibrated_score: float = Field(default=75.0, description="Normalized score after calibration")
    adjustment_reason: str = Field(default="", description="Reason for score calibration")
    evaluator_confidence: float = Field(default=0.85, description="Confidence in evaluation certainty")

    model_config = ConfigDict(from_attributes=True)


class QuestionEvaluationResponse(BaseModel):
    """Structured evaluation output for an individual interview question."""

    question_id: uuid.UUID = Field(..., description="Unique question identifier")
    depth_score: float = Field(..., ge=0.0, le=100.0, description="Technical depth score (0-100)")
    problem_solving_score: float = Field(
        ..., ge=0.0, le=100.0, description="Problem solving & tradeoff score (0-100)"
    )
    correctness_score: float = Field(
        ..., ge=0.0, le=100.0, description="Correctness & architectural validity score (0-100)"
    )
    communication_score: float = Field(
        ..., ge=0.0, le=100.0, description="Communication & conciseness score (0-100)"
    )
    relevance_score: float = Field(
        ..., ge=0.0, le=100.0, description="Relevance & confidence score (0-100)"
    )
    final_weighted_score: float = Field(
        ..., ge=0.0, le=100.0, description="Composite weighted score for question (0-100)"
    )
    feedback_summary: str = Field(..., description="Qualitative feedback assessment")
    strengths: list[str] = Field(default_factory=list, description="Demonstrated strengths")
    weaknesses: list[str] = Field(
        default_factory=list, description="Improvement opportunities & gaps"
    )
    missing_points: list[str] = Field(
        default_factory=list, description="Omitted rubric/architectural concepts"
    )
    model_answer: str = Field(..., description="Exemplar answer derived from rubric")

    # Phase 12 Multi-Dimensional & Calibration Extensions
    dimensions: list[DimensionEvaluationSchema] = Field(
        default_factory=list, description="Detailed multi-dimensional rubric breakdown"
    )
    evidence_ledger: EvidenceLedgerSchema | None = Field(
        default=None, description="Observed, inferred, and negative evidence ledger"
    )
    calibration: CalibrationMetadataSchema | None = Field(
        default=None, description="Score calibration and seniority normalization metadata"
    )
    confidence: float = Field(
        default=0.85, ge=0.0, le=1.0, description="Evaluator certainty score (0.0 - 1.0)"
    )
    rubric_type: str = Field(
        default="system_design", description="Specific rubric applied (system_design, algorithms, etc.)"
    )

    model_config = ConfigDict(from_attributes=True)


class CompetencyScores(BaseModel):
    """Platform-standard six competency dimension scores (0-100)."""

    technical_depth: float = Field(
        ..., ge=0.0, le=100.0, description="Technical depth & domain architecture"
    )
    problem_solving: float = Field(
        ..., ge=0.0, le=100.0, description="Trade-off evaluation and edge-case handling"
    )
    confidence_presence: float = Field(
        ..., ge=0.0, le=100.0, description="Assertiveness, cadence, and delivery confidence"
    )
    clarity_structure: float = Field(
        ..., ge=0.0, le=100.0, description="STAR methodology and modular structured answers"
    )
    behavioral_leadership: float = Field(
        ..., ge=0.0, le=100.0, description="Ownership, incident triage, and team leadership"
    )
    communication_conciseness: float = Field(
        ..., ge=0.0, le=100.0, description="Conciseness, filler word minimization, and clarity"
    )


class SpeechTelemetry(BaseModel):
    """Text-and-timing-derived telemetry signals."""

    speaking_pace_wpm: int | None = Field(
        default=None, description="Calculated words-per-minute pace"
    )
    filler_words: int = Field(default=0, description="Count of detected verbal filler terms")
    confidence_signal: str = Field(
        default="High", description="Categorical confidence heuristic (High, Moderate, Needs Focus)"
    )
    clarity_score: int = Field(
        default=80, ge=0, le=100, description="Derived verbal/text clarity score (0-100)"
    )


class CompetencyEvaluationInsight(BaseModel):
    """Personalized dimensional explanation with evidence, historical context, and concrete next action."""

    dimension: str = Field(..., description="Standardized competency dimension name")
    score: float = Field(..., ge=0.0, le=100.0, description="Current evaluation score (0-100)")
    evidence: str = Field(..., description="Specific qualitative evidence derived from candidate's answers")
    historical_context: str | None = Field(
        default=None, description="Longitudinal context comparing with past sessions (if available)"
    )
    what_improved: str | None = Field(
        default=None, description="What improved since baseline/previous interview"
    )
    what_needs_work: str = Field(
        ..., description="Specific opportunity for improvement identified in this session"
    )
    next_action: str = Field(..., description="Actionable next step or practice recommendation")


class InterviewReportResponse(BaseModel):
    """Comprehensive post-interview diagnostic evaluation report."""

    interview_id: uuid.UUID = Field(..., description="Interview session identifier")
    overall_score: float = Field(..., ge=0.0, le=100.0, description="Overall interview score (0-100)")
    role: str = Field(..., description="Interview role title")
    interview_mode: str = Field(..., description="Session interaction mode (text, voice, coding)")
    duration_seconds: int = Field(..., ge=0, description="Total session duration in seconds")
    competency_scores: CompetencyScores = Field(
        ..., description="Six standardized competency dimension scores"
    )
    strengths: list[str] = Field(
        default_factory=list, description="Top positive architectural and delivery highlights"
    )
    improvements: list[str] = Field(
        default_factory=list, description="Key prioritized opportunities for improvement"
    )
    speech_telemetry: SpeechTelemetry = Field(
        ..., description="Derived delivery and telemetry metrics"
    )
    question_evaluations: list[QuestionEvaluationResponse] = Field(
        default_factory=list, description="Per-question evaluation breakdown"
    )
    competency_insights: list[CompetencyEvaluationInsight] = Field(
        default_factory=list, description="Personalized dimensional evaluation explanations"
    )
    cross_answer_consistency_notes: list[str] = Field(
        default_factory=list, description="Observations on consistency or variation across candidate responses"
    )

    model_config = ConfigDict(from_attributes=True)
