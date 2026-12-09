"""Domain models and data structures for Phase 16: Voice Interview & Speech Intelligence System."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class VoiceSessionState(str, Enum):
    """Lifecycle states of an active voice interview session."""
    READY = "READY"
    AI_SPEAKING = "AI_SPEAKING"
    LISTENING = "LISTENING"
    PROCESSING = "PROCESSING"
    EVALUATING = "EVALUATING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"


class VoicePersona(str, Enum):
    """Interviewer vocal persona and tone style."""
    NEUTRAL = "interviewer_neutral"
    FRIENDLY = "interviewer_friendly"
    TECHNICAL = "interviewer_technical"
    EXECUTIVE = "interviewer_executive"


class AudioFormat(str, Enum):
    """Supported audio encoding formats."""
    WAV = "wav"
    WEBM = "webm"
    PCM = "pcm"
    MP3 = "mp3"


@dataclass
class AudioChunk:
    """Represents a discrete audio frame streamed over WebSocket or REST."""
    data: bytes
    format: AudioFormat = AudioFormat.WAV
    sample_rate: int = 16000
    channels: int = 1
    duration_ms: float = 0.0
    timestamp_ms: float = 0.0


@dataclass
class TranscriptionResult:
    """Structured result returned from speech-to-text processing."""
    transcript: str
    confidence: float
    word_count: int
    duration_seconds: float
    is_final: bool = True
    language: str = "en"
    detected_pauses_count: int = 0
    words: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class SynthesisResult:
    """Structured result returned from text-to-speech audio generation."""
    audio_bytes: bytes
    audio_base64: str
    format: str = "wav"
    sample_rate: int = 16000
    duration_seconds: float = 0.0
    text: str = ""
    voice_persona: str = VoicePersona.NEUTRAL.value


@dataclass
class VoiceTurnRecord:
    """Single turn record in an interactive voice interview."""
    turn_index: int
    question_id: str
    question_text: str
    interviewer_utterance: str
    candidate_transcript: str
    duration_seconds: float
    audio_url: str | None = None
    is_follow_up: bool = False
    evaluation_score: float | None = None


@dataclass
class VoiceSessionStatus:
    """Full snapshot of an active voice interview session."""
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
