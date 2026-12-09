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
from app.schemas.recommendation import (
    InterviewRecommendationResponse,
    ReadinessResponse,
)
from app.services.evaluation_service import EvaluationService
from app.services.recommendation_engine import (
    BaseRecommendationProvider,
    DeterministicRecommendationProvider,
    LLMRecommendationProvider,
)


class RecommendationService:
    """Business logic service managing personalized coaching recommendations, gap analysis, and interview readiness."""

    def __init__(
        self,
        recommendation_provider: BaseRecommendationProvider | None = None,
        evaluation_service: EvaluationService | None = None,
    ) -> None:
        self.provider = recommendation_provider or LLMRecommendationProvider()
        self.evaluation_service = evaluation_service or EvaluationService()


    async def _get_completed_interview(
        self, db: AsyncSession, interview_id: uuid.UUID, user_id: uuid.UUID
    ) -> Interview:
        """Helper to fetch and validate ownership of a completed interview session."""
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
                message=f"Cannot generate recommendations for interview with status '{interview.status.value}'. Interview must be COMPLETED."
            )

        # If evaluations are not yet generated, trigger auto-evaluation
        if not interview.evaluations or len(interview.evaluations) == 0:
            await self.evaluation_service.evaluate_interview(db, interview_id, user_id)
            db.expire_all()
            # Reload fresh interview with evaluations
            result = await db.execute(stmt)
            interview = result.scalar_one()

        return interview


    async def generate_recommendations(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> InterviewRecommendationResponse:
        """Generate or retrieve personalized diagnostic coaching recommendations and action plan."""
        interview = await self._get_completed_interview(db, interview_id, user_id)
        sorted_questions = sorted(interview.questions, key=lambda q: q.order_index)

        competencies = self.evaluation_service._calculate_competencies(
            sorted_questions, interview.evaluations
        )

        result = await self.provider.generate_recommendations(
            interview=interview,
            competency_scores=competencies,
            evaluations=interview.evaluations,
        )

        return InterviewRecommendationResponse(
            interview_id=result.interview_id,
            overall_score=result.overall_score,
            readiness_score=result.readiness_score,
            readiness_level=result.readiness_level,
            strongest_area=result.strongest_area,
            biggest_gap=result.biggest_gap,
            competency_gaps=result.competency_gaps,
            recommendations=result.recommendations,
            action_plan=result.action_plan,
            practice_questions=result.practice_questions,
            coaching_summary=result.coaching_summary,
            next_best_action=result.next_best_action,
        )

    async def get_recommendations(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> InterviewRecommendationResponse:
        """Retrieve personalized coaching recommendation report."""
        return await self.generate_recommendations(db, interview_id, user_id)

    async def get_readiness(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> ReadinessResponse:
        """Retrieve concise interview readiness diagnostic score and primary risk factors."""
        rec = await self.generate_recommendations(db, interview_id, user_id)
        return ReadinessResponse(
            interview_id=rec.interview_id,
            readiness_score=rec.readiness_score,
            readiness_level=rec.readiness_level,
            biggest_risk=rec.biggest_gap.get("name", "Key competency gap"),
            strongest_area=rec.strongest_area,
            next_best_action=rec.next_best_action,
        )
