import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.db.models.answer import Answer
from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.db.models.question import Question
from app.db.types import InterviewStatus
from app.schemas.interview import (
    AdaptiveDecisionResponse,
    AnswerSubmissionRequest,
    AnswerSubmissionResponse,
    ConversationTurnPublic,
    CurrentQuestionResponse,
    InterviewCreateRequest,
    InterviewResponseData,
    QuestionPublicData,
    StartInterviewResponse,
)
from app.services.adaptive_engine import (
    AdaptationAction,
    AdaptiveInterviewEngine,
    AdaptiveQuestionDecision,
)
from app.services.conversational_interviewer import ConversationalInterviewerEngine
from app.services.evaluation_engine import (
    BaseEvaluationProvider,
    DeterministicEvaluationProvider,
    LLMEvaluationProvider,
)
from app.services.question_engine import BankQuestionProvider, BaseQuestionProvider


class InterviewService:
    """Business logic service managing mock interview session lifecycle and adaptive orchestration."""

    def __init__(
        self,
        question_provider: BaseQuestionProvider | None = None,
        evaluation_provider: BaseEvaluationProvider | None = None,
        adaptive_engine: AdaptiveInterviewEngine | None = None,
        conversational_engine: ConversationalInterviewerEngine | None = None,
    ) -> None:
        self.question_provider = question_provider or BankQuestionProvider()
        self.evaluation_provider = evaluation_provider or LLMEvaluationProvider()
        self.adaptive_engine = adaptive_engine or AdaptiveInterviewEngine()
        self.conversational_engine = conversational_engine or ConversationalInterviewerEngine()



    async def create_interview(
        self,
        db: AsyncSession,
        request: InterviewCreateRequest,
        user_id: uuid.UUID,
    ) -> InterviewResponseData:
        """Initialize and persist a new mock interview session in PostgreSQL."""
        interview = Interview(
            user_id=user_id,
            title=request.title,
            interview_mode=request.interview_mode,
            difficulty_level=request.difficulty_level,
            job_id=request.job_id,
            resume_id=request.resume_id,
            status=InterviewStatus.CREATED,
            total_duration_seconds=0,
            overall_score=None,
        )
        db.add(interview)
        await db.flush()

        # Seed role-aware, difficulty-calibrated questions from Question Engine
        seed_questions = await self.question_provider.generate_questions(
            role=interview.title,
            mode=interview.interview_mode,
            difficulty=interview.difficulty_level,
            count=3,
        )

        for q_data in seed_questions:
            question = Question(
                interview_id=interview.id,
                order_index=q_data.order_index,
                category=q_data.category,
                topic=q_data.topic,
                difficulty=q_data.difficulty,
                question_text=q_data.question_text,
                context_notes=q_data.context_notes,
                ideal_answer_rubric=q_data.ideal_answer_rubric,
            )
            db.add(question)

        await db.commit()
        await db.refresh(interview)

        return InterviewResponseData.model_validate(interview)

    async def get_interview_by_id(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> InterviewResponseData:
        """Fetch a specific interview owned by the authenticated candidate."""
        stmt = select(Interview).where(
            Interview.id == interview_id,
            Interview.user_id == user_id,
        )
        result = await db.execute(stmt)
        interview = result.scalar_one_or_none()

        if not interview:
            raise NotFoundError(
                message=f"Interview session '{interview_id}' not found or access denied."
            )

        return InterviewResponseData.model_validate(interview)

    async def list_user_interviews(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        limit: int = 20,
    ) -> list[InterviewResponseData]:
        """Fetch recent interview sessions for the authenticated candidate."""
        stmt = (
            select(Interview)
            .where(Interview.user_id == user_id)
            .order_by(Interview.created_at.desc(), Interview.id.desc())
            .limit(limit)
        )
        result = await db.execute(stmt)
        interviews = result.scalars().all()

        return [InterviewResponseData.model_validate(i) for i in interviews]

    async def start_interview(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> StartInterviewResponse:
        """Transition interview session from CREATED to IN_PROGRESS and load the first question."""
        stmt = (
            select(Interview)
            .options(selectinload(Interview.questions).selectinload(Question.answer))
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

        if interview.status in (InterviewStatus.COMPLETED, InterviewStatus.ABANDONED):
            raise BadRequestError(
                message=f"Cannot start an interview that is already {interview.status.value}."
            )

        if interview.status == InterviewStatus.CREATED:
            interview.status = InterviewStatus.IN_PROGRESS

        # Ensure questions exist; if not present, generate from Question Engine
        if not interview.questions:
            seed_questions = await self.question_provider.generate_questions(
                role=interview.title,
                mode=interview.interview_mode,
                difficulty=interview.difficulty_level,
                count=3,
            )
            for q_data in seed_questions:
                question = Question(
                    interview_id=interview.id,
                    order_index=q_data.order_index,
                    category=q_data.category,
                    topic=q_data.topic,
                    difficulty=q_data.difficulty,
                    question_text=q_data.question_text,
                    context_notes=q_data.context_notes,
                    ideal_answer_rubric=q_data.ideal_answer_rubric,
                )
                db.add(question)
            await db.flush()
            # Reload questions
            stmt_reload = (
                select(Interview)
                .options(selectinload(Interview.questions).selectinload(Question.answer))
                .where(Interview.id == interview_id)
            )
            interview = (await db.execute(stmt_reload)).scalar_one()

        await db.commit()

        questions = sorted(interview.questions, key=lambda q: q.order_index)
        unanswered = [q for q in questions if q.answer is None]

        if not unanswered:
            # All questions answered already
            interview.status = InterviewStatus.COMPLETED
            if not interview.completed_at:
                interview.completed_at = datetime.now(UTC)
            await db.commit()
            raise BadRequestError(message="All questions for this interview have already been answered.")

        first_unanswered = unanswered[0]
        completed_count = len(questions) - len(unanswered)

        opening_text = self.conversational_engine.generate_opening(
            role=interview.title,
            difficulty=getattr(interview.difficulty_level, "value", str(interview.difficulty_level)),
            interview_mode=getattr(interview.interview_mode, "value", str(interview.interview_mode)),
        )
        delivery_text, _ = self.conversational_engine.generate_question_delivery(
            question_text=first_unanswered.question_text,
            category=first_unanswered.category,
            question_number=completed_count + 1,
            total_questions=len(questions),
        )

        return StartInterviewResponse(
            id=interview.id,
            status=interview.status,
            current_question=QuestionPublicData.model_validate(first_unanswered),
            question_number=completed_count + 1,
            total_questions=len(questions),
            completed_questions=completed_count,
            adaptation_action=AdaptationAction.START.value,
            adaptation_reason=f"Initial baseline question selected for {interview.title} ({interview.difficulty_level.value.upper()}).",
            target_competency=first_unanswered.category or "Technical Depth",
            adapted_difficulty=getattr(first_unanswered.difficulty, "value", str(first_unanswered.difficulty)),
            interviewer_opening=opening_text,
            interviewer_utterance=delivery_text,
        )


    async def get_current_question(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> CurrentQuestionResponse:
        """Find the active unanswered question for an interview session."""
        stmt = (
            select(Interview)
            .options(selectinload(Interview.questions).selectinload(Question.answer))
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

        questions = sorted(interview.questions, key=lambda q: q.order_index)
        total_questions = len(questions)
        unanswered = [q for q in questions if q.answer is None]
        completed_count = total_questions - len(unanswered)

        # Build chronological conversation history from previously answered questions
        conversation_history: list[ConversationTurnPublic] = []
        for q in questions:
            if q.answer is not None:
                is_q_fu = bool(q.context_notes and "[FOLLOW_UP" in q.context_notes)
                conversation_history.append(
                    ConversationTurnPublic(
                        question_id=q.id,
                        order_index=q.order_index,
                        question_text=q.question_text,
                        category=q.category,
                        topic=q.topic,
                        difficulty=getattr(q.difficulty, "value", str(q.difficulty)),
                        is_follow_up=is_q_fu,
                        candidate_answer=q.answer.candidate_answer,
                        duration_seconds=q.answer.duration_seconds,
                        submitted_at=q.answer.submitted_at,
                    )
                )

        if total_questions == 0:
            return CurrentQuestionResponse(
                interview_id=interview.id,
                status=interview.status,
                question=None,
                question_number=0,
                total_questions=0,
                completed_questions=0,
                interview_completed=False,
                conversation_history=conversation_history,
            )

        if len(unanswered) == 0:
            if interview.status == InterviewStatus.IN_PROGRESS:
                interview.status = InterviewStatus.COMPLETED
                if not interview.completed_at:
                    interview.completed_at = datetime.now(UTC)
                await db.commit()

            return CurrentQuestionResponse(
                interview_id=interview.id,
                status=interview.status,
                question=None,
                question_number=total_questions,
                total_questions=total_questions,
                completed_questions=total_questions,
                interview_completed=True,
                conversation_history=conversation_history,
            )

        current_q = unanswered[0]
        is_fu = bool(current_q.context_notes and "[FOLLOW_UP" in current_q.context_notes)
        fu_depth_type: str | None = None
        if is_fu and current_q.ideal_answer_rubric and "on " in current_q.ideal_answer_rubric:
            try:
                fu_depth_type = current_q.ideal_answer_rubric.split("on ")[1].split(" based")[0]
            except Exception:
                fu_depth_type = "architectural trade-offs"

        previous_category: str | None = None
        if completed_count > 0:
            last_answered = [q for q in questions if q.answer is not None][-1]
            previous_category = last_answered.category

        delivery_text, transition_phrase = self.conversational_engine.generate_question_delivery(
            question_text=current_q.question_text,
            category=current_q.category,
            question_number=completed_count + 1,
            total_questions=total_questions,
            previous_category=previous_category,
        )

        return CurrentQuestionResponse(
            interview_id=interview.id,
            status=interview.status,
            question=QuestionPublicData.model_validate(current_q),
            question_number=completed_count + 1,
            total_questions=total_questions,
            completed_questions=completed_count,
            interview_completed=False,
            interviewer_utterance=delivery_text,
            is_follow_up=is_fu,
            follow_up_depth_type=fu_depth_type,
            topic_transition=transition_phrase,
            conversation_history=conversation_history,
        )

    async def submit_answer(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        question_id: uuid.UUID,
        request: AnswerSubmissionRequest,
        user_id: uuid.UUID,
    ) -> AnswerSubmissionResponse:
        """Record candidate answer, evaluate on-the-fly, and adaptively calibrate the next question."""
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

        if interview.status != InterviewStatus.IN_PROGRESS:
            if interview.status == InterviewStatus.CREATED:
                interview.status = InterviewStatus.IN_PROGRESS
            else:
                raise BadRequestError(
                    message=f"Cannot submit answer: Interview is {interview.status.value}."
                )

        questions = sorted(interview.questions, key=lambda q: q.order_index)
        total_questions = len(questions)

        # Locate question in interview
        target_question = next((q for q in questions if q.id == question_id), None)
        if not target_question:
            raise NotFoundError(message="Question does not belong to this interview session.")

        if target_question.answer is not None:
            raise ConflictError(message="An answer has already been submitted for this question.")

        # Enforce sequential question answering
        unanswered = [q for q in questions if q.answer is None]
        if unanswered and unanswered[0].id != question_id:
            raise BadRequestError(message="Questions must be answered in strict sequential order.")

        # Enforce non-empty answer and valid duration
        cleaned_answer = request.candidate_answer.strip()
        if not cleaned_answer:
            raise BadRequestError(message="Candidate answer cannot be empty or contain only whitespace.")

        if request.duration_seconds < 0 or request.duration_seconds > 7200:
            raise BadRequestError(message="Invalid answer duration: must be between 0 and 7200 seconds.")

        # Persist candidate answer
        answer = Answer(
            question_id=question_id,
            candidate_answer=cleaned_answer,
            audio_transcript=request.audio_transcript,
            audio_recording_url=request.audio_recording_url,
            duration_seconds=request.duration_seconds,
        )
        db.add(answer)
        target_question.answer = answer
        interview.total_duration_seconds += request.duration_seconds
        await db.flush()

        # On-the-fly Answer Evaluation for Adaptive Intelligence
        eval_result = await self.evaluation_provider.evaluate_answer(
            question=target_question, answer=answer
        )
        existing_eval = next((e for e in interview.evaluations if e.question_id == question_id), None)
        if not existing_eval:
            from app.services.evaluation_service import serialize_evaluation_feedback

            eval_record = Evaluation(
                interview_id=interview.id,
                question_id=target_question.id,
                correctness_score=eval_result.correctness_score,
                depth_score=eval_result.depth_score,
                relevance_score=eval_result.relevance_score,
                problem_solving_score=eval_result.problem_solving_score,
                communication_score=eval_result.communication_score,
                final_weighted_score=eval_result.final_weighted_score,
                feedback_summary=serialize_evaluation_feedback(eval_result),
                strengths=eval_result.strengths,
                weaknesses=eval_result.weaknesses,
                missing_points=eval_result.missing_points,
                model_answer=eval_result.model_answer,
            )
            db.add(eval_record)
            await db.flush()

        # Refresh all evaluations for this interview
        stmt_evals = select(Evaluation).where(Evaluation.interview_id == interview_id)
        evaluations = (await db.execute(stmt_evals)).scalars().all()

        completed_count = (total_questions - len(unanswered)) + 1
        remaining_unanswered = len(unanswered) - 1

        # Adaptive Decision Computation
        decision = self.adaptive_engine.decide_next_step(interview, evaluations)

        # Check if interview should terminate
        if decision.should_complete or remaining_unanswered == 0:
            interview.status = InterviewStatus.COMPLETED
            interview.completed_at = datetime.now(UTC)
            if evaluations:
                total_w = 0.0
                weighted_sum = 0.0
                for q, e in zip(questions, evaluations, strict=False):
                    is_fu = bool(q.context_notes and "[FOLLOW_UP" in q.context_notes)
                    w = 0.4 if is_fu else 1.0
                    weighted_sum += e.final_weighted_score * w
                    total_w += w
                interview.overall_score = round(weighted_sum / max(0.1, total_w), 1)
            await db.commit()

            completion_utterance = self.conversational_engine.generate_completion_utterance(
                completed_count=completed_count,
                overall_score=interview.overall_score,
            )

            return AnswerSubmissionResponse(
                submitted_question_id=question_id,
                next_question=None,
                question_number=total_questions,
                total_questions=total_questions,
                completed_questions=completed_count,
                interview_completed=True,
                adaptation_action=decision.action.value,
                adaptation_reason=decision.reason,
                target_competency=decision.target_competency,
                adapted_difficulty=getattr(decision.difficulty, "value", str(decision.difficulty)),
                is_follow_up=False,
                interviewer_utterance=completion_utterance,
            )

        # Conversational Interviewer Evaluation & Decision
        is_already_follow_up = bool(
            target_question.context_notes and "[FOLLOW_UP" in target_question.context_notes
        )
        is_near_comp = bool(completed_count >= total_questions - 1)

        interviewer_decision = await self.conversational_engine.decide_follow_up_or_transition(
            role=interview.title,
            parent_question_text=target_question.question_text,
            target_competency=target_question.category or "Technical Depth",
            ideal_rubric=target_question.ideal_answer_rubric,
            candidate_answer=cleaned_answer,
            score=float(eval_result.final_weighted_score),
            missing_points=eval_result.missing_points,
            evaluation_feedback=eval_result.feedback_summary,
            already_followed_up=is_already_follow_up,
            is_near_completion=is_near_comp,
        )

        is_fu = bool(
            interviewer_decision.is_follow_up
            and interviewer_decision.follow_up_question_text
            and not is_already_follow_up
            and not is_near_comp
        )

        # Calibrate subsequent question from Adaptive Engine or Follow-up Decision
        if remaining_unanswered > 0:
            next_q = unanswered[1]
            if is_fu and interviewer_decision.follow_up_question_text:
                next_q.topic = f"Follow-up: {target_question.topic}"
                next_q.category = target_question.category
                next_q.difficulty = getattr(decision.difficulty, "value", str(decision.difficulty))
                next_q.question_text = interviewer_decision.follow_up_question_text
                next_q.context_notes = f"[FOLLOW_UP:{target_question.id}] {interviewer_decision.rationale}"
                next_q.ideal_answer_rubric = f"Evaluate follow-up precision on {interviewer_decision.follow_up_depth_type or 'trade-offs'} based on parent question."
                delivery_text = interviewer_decision.interviewer_utterance
                transition_phrase = None
            else:
                next_q.topic = decision.topic
                next_q.category = decision.category
                next_q.difficulty = decision.difficulty
                next_q.question_text = decision.question_text
                next_q.context_notes = decision.context_notes
                next_q.ideal_answer_rubric = decision.ideal_answer_rubric
                delivery_text, transition_phrase = self.conversational_engine.generate_question_delivery(
                    question_text=next_q.question_text,
                    category=next_q.category,
                    question_number=completed_count + 1,
                    total_questions=total_questions,
                    previous_category=target_question.category,
                )
        else:
            if is_fu and interviewer_decision.follow_up_question_text:
                next_q = Question(
                    interview_id=interview.id,
                    order_index=completed_count + 1,
                    category=target_question.category,
                    topic=f"Follow-up: {target_question.topic}",
                    difficulty=getattr(decision.difficulty, "value", str(decision.difficulty)),
                    question_text=interviewer_decision.follow_up_question_text,
                    context_notes=f"[FOLLOW_UP:{target_question.id}] {interviewer_decision.rationale}",
                    ideal_answer_rubric=f"Evaluate follow-up precision on {interviewer_decision.follow_up_depth_type or 'trade-offs'}.",
                )
                delivery_text = interviewer_decision.interviewer_utterance
                transition_phrase = None
            else:
                next_q = Question(
                    interview_id=interview.id,
                    order_index=completed_count + 1,
                    category=decision.category,
                    topic=decision.topic,
                    difficulty=decision.difficulty,
                    question_text=decision.question_text,
                    context_notes=decision.context_notes,
                    ideal_answer_rubric=decision.ideal_answer_rubric,
                )
                delivery_text, transition_phrase = self.conversational_engine.generate_question_delivery(
                    question_text=next_q.question_text,
                    category=next_q.category,
                    question_number=completed_count + 1,
                    total_questions=completed_count + 1,
                    previous_category=target_question.category,
                )
            db.add(next_q)
            await db.flush()
            total_questions = completed_count + 1

        await db.commit()

        return AnswerSubmissionResponse(
            submitted_question_id=question_id,
            next_question=QuestionPublicData.model_validate(next_q),
            question_number=completed_count + 1,
            total_questions=total_questions,
            completed_questions=completed_count,
            interview_completed=False,
            adaptation_action=decision.action.value,
            adaptation_reason=decision.reason,
            target_competency=decision.target_competency,
            adapted_difficulty=getattr(decision.difficulty, "value", str(decision.difficulty)),
            is_follow_up=is_fu,
            interviewer_utterance=interviewer_decision.interviewer_utterance or delivery_text,
            topic_transition=transition_phrase or interviewer_decision.topic_transition,
            follow_up_depth_type=interviewer_decision.follow_up_depth_type if is_fu else None,
        )

    async def get_next_adaptive_question(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> AdaptiveDecisionResponse:
        """Explicitly retrieve the next adaptive question decision."""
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

        if interview.status != InterviewStatus.IN_PROGRESS:
            raise BadRequestError(
                message=f"Cannot query next adaptive question: Interview is {interview.status.value}."
            )

        questions = sorted(interview.questions, key=lambda q: q.order_index)
        unanswered = [q for q in questions if q.answer is None]
        completed_count = len(questions) - len(unanswered)

        if not unanswered:
            decision = self.adaptive_engine.decide_next_step(interview, interview.evaluations)
            return AdaptiveDecisionResponse(
                interview_id=interview.id,
                question=None,
                adaptation_action=decision.action.value,
                adaptation_reason=decision.reason,
                target_competency=decision.target_competency,
                adapted_difficulty=getattr(decision.difficulty, "value", str(decision.difficulty)),
                question_number=len(questions),
                completed_questions=completed_count,
                interview_completed=True,
            )

        next_q = unanswered[0]
        decision = self.adaptive_engine.decide_next_step(interview, interview.evaluations)

        return AdaptiveDecisionResponse(
            interview_id=interview.id,
            question=QuestionPublicData.model_validate(next_q),
            adaptation_action=decision.action.value,
            adaptation_reason=decision.reason,
            target_competency=decision.target_competency,
            adapted_difficulty=getattr(decision.difficulty, "value", str(decision.difficulty)),
            question_number=completed_count + 1,
            completed_questions=completed_count,
            interview_completed=False,
        )



    async def cancel_interview(
        self,
        db: AsyncSession,
        interview_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> InterviewResponseData:
        """Cancel an in-progress or created interview session."""
        stmt = select(Interview).where(
            Interview.id == interview_id,
            Interview.user_id == user_id,
        )
        result = await db.execute(stmt)
        interview = result.scalar_one_or_none()

        if not interview:
            raise NotFoundError(
                message=f"Interview session '{interview_id}' not found or access denied."
            )

        if interview.status == InterviewStatus.COMPLETED:
            raise BadRequestError(message="Cannot cancel an already completed interview session.")

        interview.status = InterviewStatus.ABANDONED
        interview.completed_at = datetime.now(UTC)

        await db.commit()
        await db.refresh(interview)

        return InterviewResponseData.model_validate(interview)
