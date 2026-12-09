import uuid
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator


class LLMQuestionEvaluationOutput(BaseModel):
    """Strictly validated structured response schema for LLM-based question evaluation."""

    depth_score: float = Field(..., ge=0.0, le=100.0, description="Technical depth score (0-100)")
    problem_solving_score: float = Field(..., ge=0.0, le=100.0, description="Problem solving score (0-100)")
    correctness_score: float = Field(..., ge=0.0, le=100.0, description="Correctness score (0-100)")
    communication_score: float = Field(..., ge=0.0, le=100.0, description="Communication score (0-100)")
    relevance_score: float = Field(..., ge=0.0, le=100.0, description="Relevance score (0-100)")
    feedback_summary: str = Field(..., min_length=5, max_length=2000, description="Constructive feedback summary")
    strengths: list[str] = Field(default_factory=list, description="Demonstrated candidate strengths")
    weaknesses: list[str] = Field(default_factory=list, description="Identified areas for improvement")
    missing_points: list[str] = Field(default_factory=list, description="Omitted rubric and technical concepts")
    model_answer: str = Field(..., min_length=10, max_length=3000, description="Exemplar answer grounded in rubric")

    # Phase 12 Evidence & Confidence extensions
    observed_evidence: list[str] = Field(default_factory=list, description="Verbatim or demonstrated facts from candidate answer")
    inferred_evidence: list[str] = Field(default_factory=list, description="Reasonable deductions drawn by evaluator")
    negative_evidence: list[str] = Field(default_factory=list, description="Incorrect technical claims or omitted required constraints")
    evaluator_confidence: float = Field(default=0.85, ge=0.0, le=1.0, description="Evaluator certainty score (0.0 - 1.0)")
    dimensions: list[dict[str, Any]] = Field(default_factory=list, description="Optional per-dimension evaluation details")

    @field_validator(
        "strengths",
        "weaknesses",
        "missing_points",
        "observed_evidence",
        "inferred_evidence",
        "negative_evidence",
        mode="before",
    )
    @classmethod
    def sanitize_string_lists(cls, v: Any) -> list[str]:
        if isinstance(v, list):
            return [str(item).strip() for item in v if str(item).strip()]
        elif isinstance(v, str):
            return [line.strip("- *").strip() for line in v.split("\n") if line.strip()]
        return []

    @field_validator("evaluator_confidence", mode="before")
    @classmethod
    def sanitize_confidence(cls, v: Any) -> float:
        try:
            val = float(v)
            return max(0.0, min(1.0, val))
        except (ValueError, TypeError):
            return 0.85

    model_config = ConfigDict(extra="ignore")


class LLMCoachingRecommendationOutput(BaseModel):
    """Strictly validated structured output for LLM coaching enhancement."""

    coaching_summary: str = Field(..., min_length=10, max_length=3000, description="Personalized coaching assessment")
    next_best_action: str = Field(..., min_length=5, max_length=1000, description="Immediate high-impact practice action")

    model_config = ConfigDict(extra="ignore")


class LLMAdaptiveFollowUpOutput(BaseModel):
    """Strictly validated structured output for LLM-generated adaptive follow-up questions."""

    question_text: str = Field(..., min_length=10, max_length=2000, description="Targeted follow-up question text")
    topic: str = Field(..., min_length=3, max_length=200, description="Specific competency topic")
    category: str = Field(default="System Architecture", min_length=2, max_length=100, description="Interview category")
    difficulty: str = Field(..., description="Target difficulty level (easy, medium, hard)")
    target_competency: str = Field(..., min_length=3, max_length=100, description="Targeted competency gap")
    ideal_answer_rubric: str = Field(..., min_length=10, max_length=2000, description="Evaluation rubric for follow-up")
    context_notes: str | None = Field(default=None, description="Architecture context notes")
    rationale: str = Field(..., min_length=5, max_length=1000, description="Pedagogical rationale for follow-up")

    @field_validator("difficulty", mode="before")
    @classmethod
    def sanitize_difficulty(cls, v: Any) -> str:
        s = str(v).lower().strip()
        if s not in ["easy", "medium", "hard"]:
            return "medium"
        return s

    model_config = ConfigDict(extra="ignore")


class AIUsageMetrics(BaseModel):
    """Observability telemetry captured per external AI request."""

    provider: str = Field(..., description="AI provider name (openai, gemini, deterministic)")
    model: str = Field(..., description="Model identifier")
    operation: str = Field(..., description="Operation type (evaluate_answer, recommendations, adaptive_question)")
    prompt_tokens: int | None = Field(default=None, description="Prompt token count")
    completion_tokens: int | None = Field(default=None, description="Completion token count")
    total_tokens: int | None = Field(default=None, description="Total token count")
    latency_ms: float = Field(..., description="Request round-trip latency in milliseconds")
    success: bool = Field(..., description="Whether LLM call succeeded")
    fallback_used: bool = Field(default=False, description="Whether deterministic fallback was triggered")
    error_type: str | None = Field(default=None, description="Error class name if failed")
