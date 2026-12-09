"""Pydantic schemas for Phase 17: Communication Analysis and Adaptive Coaching APIs."""

from pydantic import BaseModel, Field
from app.services.coaching.models import (
    AnswerStructureType,
    CoachingPriorityLevel,
    CoachingRecommendationCategory,
    EvidenceClassification,
)


class LinguisticSignalsSchema(BaseModel):
    word_count: int
    sentence_count: int
    avg_sentence_length: float
    repetition_ratio: float
    repeated_phrases: list[str] = Field(default_factory=list)
    active_voice_ratio: float
    first_person_ownership_ratio: float
    vague_term_count: int
    vague_terms_found: list[str] = Field(default_factory=list)
    unsupported_claim_count: int
    filler_count: int
    filler_rate_per_100_words: float
    cadence_wpm: float | None = None
    directness_score_hint: float = 75.0


class StructureAnalysisSchema(BaseModel):
    detected_structure: AnswerStructureType
    confidence: float
    components_detected: list[str]
    missing_components: list[str]
    supporting_evidence: dict[str, str] = Field(default_factory=dict)
    evidence_classification: EvidenceClassification
    structural_feedback: str


class FillerAnalysisSchema(BaseModel):
    total_fillers: int
    filler_rate_per_100: float
    top_fillers: list[tuple[str, int]] = Field(default_factory=list)
    cadence_wpm: float | None = None
    examples_with_context: list[str] = Field(default_factory=list)
    classification: EvidenceClassification
    feedback: str


class CommunicationDimensionSchema(BaseModel):
    dimension_name: str
    score: float
    weight: float
    level: str
    evidence: str
    explanation: str
    classification: EvidenceClassification


class BeforeAfterCoachingSchema(BaseModel):
    original_pattern: str
    detected_issue: str
    coaching_rule: str
    recommended_structure: str
    improved_example: str
    is_illustrative_example: bool = True


class CoachingRecommendationSchema(BaseModel):
    recommendation_id: str
    category: CoachingRecommendationCategory
    title: str
    issue_description: str
    recommendation_text: str
    why_generated: str
    priority_score: float
    priority_level: CoachingPriorityLevel
    recommended_exercise: str
    before_after_example: BeforeAfterCoachingSchema | None = None
    evidence_classification: EvidenceClassification = EvidenceClassification.OBSERVED
    rag_context_grounded: bool = False
    rag_citation: str | None = None


class QuestionCommunicationSchema(BaseModel):
    question_id: str
    question_order: int
    question_text: str
    category: str
    candidate_answer: str
    duration_seconds: int
    overall_communication_score: float
    dimensions: list[CommunicationDimensionSchema]
    structure: StructureAnalysisSchema
    fillers: FillerAnalysisSchema
    signals: LinguisticSignalsSchema
    strengths: list[str]
    growth_areas: list[str]


class LongitudinalCommunicationTrendSchema(BaseModel):
    metric_name: str
    current_value: float
    previous_value: float | None = None
    change_value: float | None = None
    trend_direction: str  # "UP", "DOWN", "STABLE"
    target_value: float = 85.0


class CommunicationAnalysisResponse(BaseModel):
    interview_id: str
    candidate_id: str
    overall_communication_score: float
    dimensions: list[CommunicationDimensionSchema]
    question_analyses: list[QuestionCommunicationSchema]
    aggregate_structure_distribution: dict[str, int]
    aggregate_filler_summary: FillerAnalysisSchema
    top_strengths: list[str]
    top_weaknesses: list[str]
    priority_improvement_area: str
    recommendations: list[CoachingRecommendationSchema]
    longitudinal_trends: list[LongitudinalCommunicationTrendSchema]
    rag_guidance: list[str] = Field(default_factory=list)
    security_notice: str


class CoachingRecommendationsResponse(BaseModel):
    candidate_id: str
    recommendations: list[CoachingRecommendationSchema]
    priority_focus: str
    total_recommendations: int


class CoachingProfileResponse(BaseModel):
    candidate_id: str
    overall_communication_readiness: float
    strengths: list[str]
    weaknesses: list[str]
    structure_discipline_rate: float  # % of answers following STAR/PAR
    avg_filler_rate: float
    longitudinal_trends: list[LongitudinalCommunicationTrendSchema]
    top_priority_recommendation: CoachingRecommendationSchema | None = None
