"""Pydantic schemas for Phase 16: Voice Interview & Speech Intelligence System."""

from typing import Any
from pydantic import BaseModel, ConfigDict, Field

from app.services.voice.models import VoicePersona, VoiceSessionState


class TranscribeAudioRequest(BaseModel):
    """Payload for transcribing base64-encoded audio data."""
    audio_base64: str = Field(..., description="Base64-encoded binary audio data")
    audio_format: str = Field(default="wav", description="Audio container format (wav, webm, pcm, mp3)")
    sample_rate: int = Field(default=16000, ge=8000, le=48000, description="Sample rate in Hz")
    expected_context: str | None = Field(default=None, description="Optional expected speech context or domain vocabulary")


class WordTimestamp(BaseModel):
    """Detailed timestamp metadata for a transcribed word."""
    word: str
    start: float
    end: float
    confidence: float


class TranscribeAudioResponse(BaseModel):
    """Structured transcription output."""
    transcript: str = Field(..., description="Transcribed textual speech content")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Transcription confidence score (0.0 - 1.0)")
    word_count: int = Field(..., ge=0, description="Total word count")
    duration_seconds: float = Field(..., ge=0.0, description="Calculated duration of speech in seconds")
    language: str = Field(default="en", description="Identified language code")
    words: list[WordTimestamp] = Field(default_factory=list, description="Word-level timestamps")
    security_notice: str = Field(
        default="DEVELOPMENT-ONLY / NOT PRODUCTION-VERIFIED (Local Audio Engine)",
        description="Execution security environment boundary disclosure",
    )


class SynthesizeAudioRequest(BaseModel):
    """Payload for synthesizing text into spoken audio."""
    text: str = Field(..., min_length=1, max_length=5000, description="Text string to synthesize")
    persona: str = Field(
        default=VoicePersona.NEUTRAL.value,
        description="Interviewer vocal persona (interviewer_neutral, interviewer_friendly, interviewer_technical, interviewer_executive)",
    )
    speed: float = Field(default=1.0, ge=0.5, le=2.0, description="Speech rate speed multiplier")


class SynthesizeAudioResponse(BaseModel):
    """Structured synthesis output with base64 audio payload."""
    audio_base64: str = Field(..., description="Base64-encoded WAV audio data")
    format: str = Field(default="wav", description="Audio format")
    sample_rate: int = Field(default=16000, description="Audio sample rate in Hz")
    duration_seconds: float = Field(..., description="Calculated duration of speech in seconds")
    text: str = Field(..., description="Synthesized text content")
    voice_persona: str = Field(..., description="Applied interviewer vocal persona")
    security_notice: str = Field(
        default="DEVELOPMENT-ONLY / NOT PRODUCTION-VERIFIED (Local Audio Engine)",
        description="Execution security environment boundary disclosure",
    )


class NextQuestionDelivery(BaseModel):
    """Details of next question delivered in voice session."""
    question_id: str
    order_index: int
    category: str
    question_text: str
    interviewer_utterance: str | None = None


class VoiceTurnSubmitRequest(BaseModel):
    """Payload for submitting candidate spoken response for active question."""
    candidate_transcript: str = Field(..., min_length=1, max_length=10000, description="Candidate transcribed response")
    duration_seconds: float = Field(default=0.0, ge=0.0, le=7200.0, description="Time spent responding in seconds")
    audio_url: str | None = Field(default=None, max_length=512, description="Optional audio storage reference URL")


class VoiceTurnSubmitResponse(BaseModel):
    """Response returned upon submitting a voice interview turn."""
    interview_id: str
    question_id: str
    transcript: str
    duration_seconds: int
    session_completed: bool
    next_question: NextQuestionDelivery | None = None
    overall_score: float | None = None


class VoiceSessionStatusResponse(BaseModel):
    """Comprehensive snapshot of an active voice interview session."""
    interview_id: str
    state: VoiceSessionState
    question_number: int
    total_questions: int
    active_question_id: str | None
    active_question_text: str | None
    interviewer_utterance: str | None
    is_barge_in_active: bool
    persona: str
    turns_completed: int
    session_completed: bool
    security_notice: str = Field(
        default="DEVELOPMENT-ONLY / NOT PRODUCTION-VERIFIED (Local Audio Engine)",
        description="Execution security environment boundary disclosure",
    )

    model_config = ConfigDict(from_attributes=True)
