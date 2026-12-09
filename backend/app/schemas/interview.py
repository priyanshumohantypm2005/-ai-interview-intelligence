import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.db.types import DifficultyLevel, InterviewMode, InterviewStatus


class InterviewCreateRequest(BaseModel):
    """Schema for initiating a new mock interview session."""

    title: str = Field(
        default="Senior Distributed Systems Architect",
        min_length=3,
        max_length=255,
        description="Target role or interview title",
    )
    interview_mode: InterviewMode = Field(
        default=InterviewMode.TEXT,
        description="Execution mode for the interview session (text, voice, coding)",
    )
    difficulty_level: DifficultyLevel = Field(
        default=DifficultyLevel.MEDIUM,
        description="Target difficulty level (easy, medium, hard, adaptive)",
    )
    job_id: uuid.UUID | None = Field(
        default=None,
        description="Optional target job profile identifier",
    )
    resume_id: uuid.UUID | None = Field(
        default=None,
        description="Optional parsed resume identifier",
    )


class InterviewResponseData(BaseModel):
    """Public serialized representation of an interview session."""

    id: uuid.UUID = Field(..., description="Unique interview identifier")
    user_id: uuid.UUID = Field(..., description="Owner candidate user identifier")
    job_id: uuid.UUID | None = Field(default=None, description="Linked job profile ID")
    resume_id: uuid.UUID | None = Field(default=None, description="Linked candidate resume ID")
    title: str = Field(..., description="Interview role or topic title")
    interview_mode: InterviewMode = Field(..., description="Session interaction mode")
    difficulty_level: DifficultyLevel = Field(..., description="Target difficulty level")
    status: InterviewStatus = Field(..., description="Lifecycle status")
    overall_score: float | None = Field(default=None, description="Cumulative score (0-100)")
    total_duration_seconds: int = Field(default=0, description="Total session duration in seconds")
    created_at: datetime = Field(..., description="Timestamp when session was created")
    completed_at: datetime | None = Field(default=None, description="Timestamp when session ended")

    model_config = ConfigDict(from_attributes=True)


class QuestionPublicData(BaseModel):
    """Candidate-facing representation of an interview question."""

    id: uuid.UUID = Field(..., description="Unique question identifier")
    interview_id: uuid.UUID = Field(..., description="Parent interview session identifier")
    order_index: int = Field(..., description="Sequential position in interview")
    category: str = Field(..., description="High-level category (e.g. System Design)")
    topic: str = Field(..., description="Specific competency topic")
    difficulty: str = Field(..., description="Difficulty level")
    question_text: str = Field(..., description="Main question prompt")
    context_notes: str | None = Field(default=None, description="Contextual architecture guidance")

    model_config = ConfigDict(from_attributes=True)


class StartInterviewResponse(BaseModel):
    """Payload returned when an interview session transitions from CREATED to IN_PROGRESS."""

    id: uuid.UUID = Field(..., description="Interview session identifier")
    status: InterviewStatus = Field(..., description="Updated lifecycle status (IN_PROGRESS)")
    current_question: QuestionPublicData = Field(..., description="First question to answer")
    question_number: int = Field(default=1, description="Current question index (1-based)")
    total_questions: int = Field(default=3, description="Total questions in session")
    completed_questions: int = Field(default=0, description="Completed question count")
    adaptation_action: str = Field(
        default="START",
        description="Initial adaptive orchestrator action",
    )
    adaptation_reason: str = Field(
        default="Initial baseline question selected for role.",
        description="Reasoning for initial question selection",
    )
    target_competency: str = Field(
        default="Technical Depth",
        description="Primary competency evaluated in initial question",
    )
    adapted_difficulty: str = Field(
        default="medium",
        description="Current calibrated difficulty level",
    )
    interviewer_opening: str | None = Field(
        default=None,
        description="Professional conversational opening briefing by the interviewer",
    )
    interviewer_utterance: str | None = Field(
        default=None,
        description="Conversational delivery phrasing for the initial question",
    )



class ConversationTurnPublic(BaseModel):
    """Chronological turn record in an interview session."""

    question_id: uuid.UUID = Field(..., description="Question identifier")
    order_index: int = Field(..., description="Question sequential order")
    question_text: str = Field(..., description="Interviewer question prompt")
    category: str = Field(..., description="Competency dimension category")
    topic: str = Field(..., description="Target architectural or technical topic")
    difficulty: str = Field(default="medium", description="Calibrated difficulty tier")
    is_follow_up: bool = Field(default=False, description="Whether this turn was a follow-up probe")
    candidate_answer: str | None = Field(default=None, description="Candidate typed response")
    duration_seconds: int = Field(default=0, description="Duration in seconds spent answering")
    submitted_at: datetime | None = Field(default=None, description="Timestamp of submission")


class CurrentQuestionResponse(BaseModel):
    """Payload for retrieving the active unanswered question in an interview."""

    interview_id: uuid.UUID = Field(..., description="Interview session identifier")
    status: InterviewStatus = Field(..., description="Current session lifecycle status")
    question: QuestionPublicData | None = Field(
        default=None,
        description="Next question to be answered, or None if interview is complete",
    )
    question_number: int = Field(..., description="Current question index (1-based)")
    total_questions: int = Field(..., description="Total questions configured in session")
    completed_questions: int = Field(..., description="Count of answered questions")
    interview_completed: bool = Field(
        default=False,
        description="True if all questions in this session have been completed",
    )
    interviewer_utterance: str | None = Field(
        default=None,
        description="Conversational delivery phrasing for the current question",
    )
    is_follow_up: bool = Field(
        default=False,
        description="Whether the active question is a follow-up probe",
    )
    follow_up_depth_type: str | None = Field(
        default=None,
        description="Depth probe category if active question is a follow-up",
    )
    topic_transition: str | None = Field(
        default=None,
        description="Transition phrase if switching competency domains",
    )
    conversation_history: list[ConversationTurnPublic] = Field(
        default_factory=list,
        description="Chronological record of previously answered turns in this interview",
    )


class AnswerSubmissionRequest(BaseModel):
    """Payload for submitting candidate response to an active question."""

    candidate_answer: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="Candidate's text response or transcript",
    )
    duration_seconds: int = Field(
        default=0,
        ge=0,
        le=7200,
        description="Time spent answering this specific question in seconds (max 2 hours)",
    )
    audio_transcript: str | None = Field(
        default=None,
        max_length=10000,
        description="Optional raw speech-to-text transcript",
    )
    audio_recording_url: str | None = Field(
        default=None,
        max_length=512,
        description="Optional audio recording URL",
    )

    @field_validator("candidate_answer")
    @classmethod
    def validate_non_empty_answer(cls, v: str) -> str:
        """Ensure candidate answer is not empty or whitespace-only."""
        stripped = v.strip()
        if not stripped:
            raise ValueError("Candidate answer cannot be empty or contain only whitespace.")
        return stripped


class AnswerSubmissionResponse(BaseModel):
    """Payload returned after submitting an answer."""

    submitted_question_id: uuid.UUID = Field(..., description="Identifier of answered question")
    next_question: QuestionPublicData | None = Field(
        default=None,
        description="Subsequent question in the interview sequence, or None if finished",
    )
    question_number: int = Field(..., description="Next active question number")
    total_questions: int = Field(..., description="Total questions in session")
    completed_questions: int = Field(..., description="Total answered questions so far")
    interview_completed: bool = Field(
        ...,
        description="True if the final question was answered and session is completed",
    )
    adaptation_action: str = Field(
        default="CONTINUE",
        description="Adaptive action triggered by latest answer evaluation",
    )
    adaptation_reason: str = Field(
        default="Next question selected based on performance.",
        description="Deterministic reasoning for adaptive selection",
    )
    target_competency: str = Field(
        default="Technical Depth",
        description="Targeted competency dimension for subsequent question",
    )
    adapted_difficulty: str = Field(
        default="medium",
        description="Current calibrated difficulty level",
    )
    is_follow_up: bool = Field(
        default=False,
        description="True if next question is a contextual follow-up to the previous question",
    )
    interviewer_utterance: str | None = Field(
        default=None,
        description="Conversational interviewer spoken phrasing or probe",
    )
    topic_transition: str | None = Field(
        default=None,
        description="Conversational topic transition phrase when moving between competencies",
    )
    follow_up_depth_type: str | None = Field(
        default=None,
        description="Category of follow-up (e.g. scalability, trade_offs, failure_handling, clarification)",
    )


class AdaptiveDecisionResponse(BaseModel):
    """Payload returned for explicit adaptive next-question query."""

    interview_id: uuid.UUID
    question: QuestionPublicData | None = Field(
        default=None,
        description="Next adaptive question or None if session completed",
    )
    adaptation_action: str
    adaptation_reason: str
    target_competency: str
    adapted_difficulty: str
    question_number: int
    completed_questions: int
    interview_completed: bool
