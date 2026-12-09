import enum
import uuid
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator


class InterviewerState(str, enum.Enum):
    """Explicit state lifecycle for the conversational AI interviewer."""

    PREPARING = "PREPARING"
    INTRODUCTION = "INTRODUCTION"
    ASKING = "ASKING"
    LISTENING = "LISTENING"
    PROCESSING = "PROCESSING"
    EVALUATING = "EVALUATING"
    FOLLOW_UP_DECISION = "FOLLOW_UP_DECISION"
    FOLLOW_UP = "FOLLOW_UP"
    TRANSITIONING = "TRANSITIONING"
    COMPLETING = "COMPLETING"
    PAUSED = "PAUSED"
    ERROR_RECOVERY = "ERROR_RECOVERY"


class FollowUpAction(str, enum.Enum):
    """Decision action determined by the interviewer after evaluating a candidate's answer."""

    CONTINUE = "CONTINUE"
    FOLLOW_UP = "FOLLOW_UP"
    CHALLENGE = "CHALLENGE"
    REINFORCE = "REINFORCE"
    TRANSITION = "TRANSITION"


class InterviewerDecisionOutput(BaseModel):
    """Internal and external decision record for conversational next-step orchestration."""

    action: FollowUpAction = Field(
        ...,
        description="Action decided by the conversational interviewer",
    )
    is_follow_up: bool = Field(
        default=False,
        description="Whether this step is an immediate follow-up to the current question",
    )
    interviewer_utterance: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        description="Concise spoken phrasing from the professional interviewer to the candidate",
    )
    follow_up_question_text: str | None = Field(
        default=None,
        max_length=2000,
        description="Targeted follow-up question text if action is FOLLOW_UP, CHALLENGE, or REINFORCE",
    )
    topic_transition: str | None = Field(
        default=None,
        max_length=500,
        description="Smooth bridging phrase between competencies when transitioning topics",
    )
    target_competency: str = Field(
        default="Technical Depth",
        description="Targeted competency area",
    )
    follow_up_depth_type: str | None = Field(
        default=None,
        description="Category of follow-up probe (scalability, trade_offs, failure_handling, reasoning, clarification)",
    )
    rationale: str = Field(
        ...,
        min_length=5,
        max_length=1000,
        description="Candidate-friendly pedagogical reasoning for this interviewer step",
    )

    model_config = ConfigDict(extra="ignore")


class LLMInterviewerDecisionOutput(BaseModel):
    """Strictly validated structured response schema for LLM conversational decisions."""

    action: str = Field(
        ...,
        description="Decision action (CONTINUE, FOLLOW_UP, CHALLENGE, REINFORCE, TRANSITION)",
    )
    interviewer_utterance: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        description="Concise, professional candidate-facing spoken statement",
    )
    follow_up_question_text: str | None = Field(
        default=None,
        description="Follow-up question if probing deeper",
    )
    topic_transition: str | None = Field(
        default=None,
        description="Smooth transition phrasing if advancing topics",
    )
    target_competency: str = Field(
        default="Technical Depth",
        description="Targeted competency",
    )
    follow_up_depth_type: str | None = Field(
        default=None,
        description="Depth type: scalability, trade_offs, failure_handling, reasoning, or clarification",
    )
    rationale: str = Field(
        ...,
        min_length=5,
        max_length=1000,
        description="Candidate-friendly pedagogical rationale",
    )

    @field_validator("action", mode="before")
    @classmethod
    def sanitize_action(cls, v: Any) -> str:
        s = str(v).strip().upper()
        if s not in ["CONTINUE", "FOLLOW_UP", "CHALLENGE", "REINFORCE", "TRANSITION"]:
            return "CONTINUE"
        return s

    model_config = ConfigDict(extra="ignore")
