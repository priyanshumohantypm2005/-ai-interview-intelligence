from fastapi import Request

from app.core.config import Settings, get_settings
from app.services.adaptive_engine import AdaptiveInterviewEngine
from app.services.analytics_service import AnalyticsService
from app.services.evaluation_service import EvaluationService
from app.services.health_service import HealthService
from app.services.interview_service import InterviewService
from app.services.recommendation_service import RecommendationService


def get_app_settings() -> Settings:
    """Dependency injecting cached application settings."""
    return get_settings()


def get_request_id(request: Request) -> str:
    """Dependency extracting the current request ID from request state."""
    return getattr(request.state, "request_id", "unknown-request-id")


def get_health_service() -> HealthService:
    """Dependency providing the health diagnostics service."""
    return HealthService()


def get_interview_service() -> InterviewService:
    """Dependency providing the interview management service."""
    return InterviewService()


def get_evaluation_service() -> EvaluationService:
    """Dependency providing the AI evaluation and report service."""
    return EvaluationService()


def get_recommendation_service() -> RecommendationService:
    """Dependency providing the personalized coaching recommendation service."""
    return RecommendationService()


def get_analytics_service() -> AnalyticsService:
    """Dependency providing the longitudinal performance and analytics service."""
    return AnalyticsService()


def get_adaptive_engine() -> AdaptiveInterviewEngine:
    """Dependency providing the adaptive interview engine."""
    return AdaptiveInterviewEngine()


def get_candidate_intelligence_service() -> "CandidateIntelligenceService":
    """Dependency providing the candidate intelligence and personalization service."""
    from app.services.intelligence_service import CandidateIntelligenceService
    return CandidateIntelligenceService()


def get_conversational_interviewer_engine() -> "ConversationalInterviewerEngine":
    """Dependency providing the conversational interviewer engine."""
    from app.services.conversational_interviewer import ConversationalInterviewerEngine
    return ConversationalInterviewerEngine()







