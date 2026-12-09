"""Domain models and data structures for Phase 17: Communication Analysis & Adaptive Coaching."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EvidenceClassification(str, Enum):
    """Phase 12 Evidence Ledger classification standard."""
    OBSERVED = "OBSERVED"
    INFERRED = "INFERRED"
    UNKNOWN = "UNKNOWN"


class AnswerStructureType(str, Enum):
    """Recognized communication and interview answer structures."""
    STAR = "STAR"  # Situation -> Task -> Action -> Result
    PAR = "PAR"    # Problem -> Approach -> Result
    EEC = "EEC"    # Explanation -> Example -> Conclusion
    DRE = "DRE"    # Definition -> Reasoning -> Example
    UNSTRUCTURED = "UNSTRUCTURED"


class CoachingPriorityLevel(str, Enum):
    """Deterministic urgency level for personalized coaching recommendations."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class CoachingRecommendationCategory(str, Enum):
    """Functional categorization for adaptive coaching actions."""
    STRUCTURE = "STRUCTURE"
    CONCISENESS = "CONCISENESS"
    CLARITY = "CLARITY"
    DIRECTNESS = "DIRECTNESS"
    EVIDENCE = "EVIDENCE"
    PROFESSIONAL_LANGUAGE = "PROFESSIONAL_LANGUAGE"
    INTERVIEW_BEHAVIOR = "INTERVIEW_BEHAVIOR"


@dataclass
class LinguisticSignals:
    """Quantitative linguistic characteristics extracted from candidate text."""
    word_count: int = 0
    sentence_count: int = 0
    avg_sentence_length: float = 0.0
    repetition_ratio: float = 0.0
    repeated_phrases: list[str] = field(default_factory=list)
    active_voice_ratio: float = 0.0
    first_person_ownership_ratio: float = 0.0
    vague_term_count: int = 0
    vague_terms_found: list[str] = field(default_factory=list)
    unsupported_claim_count: int = 0
    filler_count: int = 0
    filler_rate_per_100_words: float = 0.0
    cadence_wpm: float | None = None
    directness_score_hint: float = 75.0


@dataclass
class StructureAnalysis:
    """Detailed structural framework breakdown for an answer."""
    detected_structure: AnswerStructureType
    confidence: float
    components_detected: list[str]
    missing_components: list[str]
    supporting_evidence: dict[str, str]  # component -> excerpt
    evidence_classification: EvidenceClassification
    structural_feedback: str


@dataclass
class FillerAnalysis:
    """Verbal hesitation and filler word occurrences."""
    total_fillers: int
    filler_rate_per_100: float
    top_fillers: list[tuple[str, int]]  # (word, count)
    cadence_wpm: float | None
    examples_with_context: list[str]
    classification: EvidenceClassification
    feedback: str


@dataclass
class CommunicationDimensionScore:
    """Transparent dimension score contributing to the overall communication score."""
    dimension_name: str
    score: float
    weight: float
    level: str  # "Strong", "Competent", "Developing"
    evidence: str
    explanation: str
    classification: EvidenceClassification


@dataclass
class BeforeAfterCoachingExample:
    """Concrete transformational guidance contrasting original and refined responses."""
    original_pattern: str
    detected_issue: str
    coaching_rule: str
    recommended_structure: str
    improved_example: str
    is_illustrative_example: bool = True


@dataclass
class CoachingRecommendation:
    """Actionable adaptive coaching directive prioritized deterministically."""
    recommendation_id: str
    category: CoachingRecommendationCategory
    title: str
    issue_description: str
    recommendation_text: str
    why_generated: str
    priority_score: float  # 0 to 100
    priority_level: CoachingPriorityLevel
    recommended_exercise: str
    before_after_example: BeforeAfterCoachingExample | None = None
    evidence_classification: EvidenceClassification = EvidenceClassification.OBSERVED
    rag_context_grounded: bool = False
    rag_citation: str | None = None


@dataclass
class QuestionCommunicationAnalysis:
    """Granular communication analysis for an individual question response."""
    question_id: str
    question_order: int
    question_text: str
    category: str
    candidate_answer: str
    duration_seconds: int
    overall_communication_score: float
    dimensions: list[CommunicationDimensionScore]
    structure: StructureAnalysis
    fillers: FillerAnalysis
    signals: LinguisticSignals
    strengths: list[str]
    growth_areas: list[str]


@dataclass
class LongitudinalCommunicationTrend:
    """Historical progression of key communication metrics across interviews."""
    metric_name: str
    current_value: float
    previous_value: float | None
    change_value: float | None
    trend_direction: str  # "UP", "DOWN", "STABLE"
    target_value: float = 85.0


@dataclass
class CommunicationAnalysisResult:
    """Consolidated communication assessment and adaptive coaching synthesis for an interview."""
    interview_id: str
    candidate_id: str
    overall_communication_score: float
    dimensions: list[CommunicationDimensionScore]
    question_analyses: list[QuestionCommunicationAnalysis]
    aggregate_structure_distribution: dict[str, int]
    aggregate_filler_summary: FillerAnalysis
    top_strengths: list[str]
    top_weaknesses: list[str]
    priority_improvement_area: str
    recommendations: list[CoachingRecommendation]
    longitudinal_trends: list[LongitudinalCommunicationTrend]
    rag_guidance: list[str] = field(default_factory=list)
    security_notice: str = "Candidate text processed as untrusted input. Grounded on Phase 12 Evidence Ledger."
