import uuid
from dataclasses import dataclass, field


@dataclass
class DimensionEvaluation:
    """Evaluated score, evidence, and qualitative assessment for a single rubric dimension."""

    dimension_name: str
    score: float
    max_score: float = 100.0
    weight: float = 0.2
    level: str = "Competent"
    evidence: str = ""
    explanation: str = ""
    confidence: float = 0.85

    def __post_init__(self) -> None:
        self.score = max(0.0, min(float(self.max_score), float(self.score)))
        self.confidence = max(0.0, min(1.0, float(self.confidence)))


@dataclass
class EvidenceLedger:
    """Explicit distinction between observed facts, deductions, unmentioned items, and negative evidence."""

    observed_evidence: list[str] = field(default_factory=list)
    inferred_evidence: list[str] = field(default_factory=list)
    unknown_evidence: list[str] = field(default_factory=list)
    negative_evidence: list[str] = field(default_factory=list)


@dataclass
class CalibrationMetadata:
    """Seniority, difficulty, and confidence normalization details for an evaluation."""

    seniority_standard: str = "senior"
    difficulty_level: str = "medium"
    rubric_type: str = "system_design"
    raw_score: float = 75.0
    calibrated_score: float = 75.0
    adjustment_reason: str = "Standard rubric normalization"
    evaluator_confidence: float = 0.85


@dataclass
class QuestionEvaluationResult:
    """Internal evaluation computation result for an individual question."""

    question_id: uuid.UUID
    depth_score: float
    problem_solving_score: float
    correctness_score: float
    communication_score: float
    relevance_score: float
    final_weighted_score: float
    feedback_summary: str
    strengths: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    missing_points: list[str] = field(default_factory=list)
    model_answer: str = ""
    dimensions: list[DimensionEvaluation] = field(default_factory=list)
    evidence_ledger: EvidenceLedger = field(default_factory=EvidenceLedger)
    calibration: CalibrationMetadata | None = None
    confidence: float = 0.85
    rubric_type: str = "system_design"

    def __post_init__(self) -> None:
        """Clamp all scores between 0.0 and 100.0 and confidence between 0.0 and 1.0."""
        self.depth_score = max(0.0, min(100.0, float(self.depth_score)))
        self.problem_solving_score = max(0.0, min(100.0, float(self.problem_solving_score)))
        self.correctness_score = max(0.0, min(100.0, float(self.correctness_score)))
        self.communication_score = max(0.0, min(100.0, float(self.communication_score)))
        self.relevance_score = max(0.0, min(100.0, float(self.relevance_score)))
        self.final_weighted_score = max(0.0, min(100.0, float(self.final_weighted_score)))
        self.confidence = max(0.0, min(1.0, float(self.confidence)))
