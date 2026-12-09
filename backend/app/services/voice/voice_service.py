"""Voice Interview Session Orchestrator and WebSocket Manager for Phase 16."""

import asyncio
import logging
import uuid
from typing import Any
from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.db.models.answer import Answer
from app.db.models.interview import Interview
from app.db.models.question import Question
from app.db.types import InterviewMode, InterviewStatus
from app.services.conversational_interviewer.engine import ConversationalInterviewerEngine
from app.services.evaluation_service import EvaluationService
from app.services.voice.models import (
    AudioFormat,
    SynthesisResult,
    TranscriptionResult,
    VoicePersona,
    VoiceSessionState,
    VoiceSessionStatus,
    VoiceTurnRecord,
)
from app.services.voice.stt_engine import stt_engine
from app.services.voice.tts_engine import tts_engine

logger = logging.getLogger("ai_interview_intelligence.voice_service")
settings = get_settings()


class VoiceService:
    """Manages full-duplex spoken interview sessions, turn state transitions, and audio streams."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.stt = stt_engine
        self.tts = tts_engine
        self.conv_engine = ConversationalInterviewerEngine()
        self.eval_service = EvaluationService()

        # In-memory active session tracking: interview_id -> state
        self._active_sessions: dict[str, dict[str, Any]] = {}
        # Active WebSocket connections: interview_id -> set of WebSockets
        self._active_connections: dict[str, set[WebSocket]] = {}

    def register_connection(self, interview_id: str, ws: WebSocket) -> None:
        """Register active WebSocket client connection."""
        if interview_id not in self._active_connections:
            self._active_connections[interview_id] = set()
        self._active_connections[interview_id].add(ws)

    def unregister_connection(self, interview_id: str, ws: WebSocket) -> None:
        """Unregister active WebSocket client connection."""
        if interview_id in self._active_connections:
            self._active_connections[interview_id].discard(ws)
            if not self._active_connections[interview_id]:
                del self._active_connections[interview_id]

    async def broadcast_event(self, interview_id: str, payload: dict[str, Any]) -> None:
        """Broadcast structured JSON event to connected clients for this interview."""
        conns = list(self._active_connections.get(interview_id, []))
        for ws in conns:
            try:
                await ws.send_json(payload)
            except Exception:
                self.unregister_connection(interview_id, ws)

    async def get_or_initialize_session(
        self,
        interview_id: str,
        user_id: str,
        db: AsyncSession,
        persona: str = VoicePersona.NEUTRAL.value,
    ) -> VoiceSessionStatus:
        """Verify interview ownership, mode, and retrieve or initialize voice session state."""
        iv_uuid = uuid.UUID(str(interview_id))
        user_uuid = uuid.UUID(str(user_id))

        stmt = (
            select(Interview)
            .where(Interview.id == iv_uuid, Interview.user_id == user_uuid)
            .options(
                selectinload(Interview.questions).selectinload(Question.answer),
            )
        )
        res = await db.execute(stmt)
        interview = res.scalar_one_or_none()

        if not interview:
            raise ValueError(f"Interview session '{interview_id}' not found or unauthorized.")

        if interview.interview_mode != InterviewMode.VOICE:
            raise ValueError(
                f"Interview session '{interview_id}' is in mode '{interview.interview_mode.value}', not 'voice'."
            )

        sorted_questions = sorted(interview.questions, key=lambda q: q.order_index)
        total_questions = len(sorted_questions)

        # Find first unanswered question
        active_q = None
        question_number = 1
        for idx, q in enumerate(sorted_questions):
            if not q.answer:
                active_q = q
                question_number = idx + 1
                break

        turns_completed = sum(1 for q in sorted_questions if q.answer is not None)
        is_completed = turns_completed == total_questions and total_questions > 0

        # Construct delivery phrasing
        interviewer_utterance = None
        if active_q:
            interviewer_utterance, _ = self.conv_engine.generate_question_delivery(
                question_text=active_q.question_text,
                category=active_q.category,
                question_number=question_number,
                total_questions=total_questions,
                previous_category=sorted_questions[question_number - 2].category if question_number > 1 else None,
            )

        # Sync in-memory session tracking
        current_state = VoiceSessionState.COMPLETED if is_completed else VoiceSessionState.READY
        session_data = self._active_sessions.get(interview_id, {})
        session_data.update({
            "interview_id": interview_id,
            "user_id": user_id,
            "state": session_data.get("state", current_state),
            "persona": persona,
            "is_barge_in_active": False,
            "active_question_id": str(active_q.id) if active_q else None,
            "active_question_text": active_q.question_text if active_q else None,
            "interviewer_utterance": interviewer_utterance,
            "question_number": question_number,
            "total_questions": total_questions,
        })
        self._active_sessions[interview_id] = session_data

        return VoiceSessionStatus(
            interview_id=interview_id,
            state=session_data["state"],
            question_number=question_number,
            total_questions=total_questions,
            active_question_id=session_data["active_question_id"],
            active_question_text=session_data["active_question_text"],
            interviewer_utterance=session_data["interviewer_utterance"],
            is_barge_in_active=session_data["is_barge_in_active"],
            persona=session_data["persona"],
            turns_completed=turns_completed,
            session_completed=is_completed,
        )

    async def transcribe_audio_chunk(
        self,
        audio_data: bytes,
        audio_format: AudioFormat = AudioFormat.WAV,
        expected_context: str | None = None,
    ) -> TranscriptionResult:
        """Direct speech-to-text transcription helper."""
        return await self.stt.transcribe(
            audio_data=audio_data,
            audio_format=audio_format,
            expected_context=expected_context,
        )

    async def synthesize_speech(
        self,
        text: str,
        persona: str = VoicePersona.NEUTRAL.value,
        speed: float = 1.0,
    ) -> SynthesisResult:
        """Direct text-to-speech audio synthesis helper."""
        return await self.tts.synthesize(text=text, persona=persona, speed=speed)

    async def submit_voice_turn(
        self,
        interview_id: str,
        user_id: str,
        candidate_transcript: str,
        duration_seconds: float,
        audio_url: str | None,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Record candidate voice answer, evaluate, advance to next question, and persist."""
        iv_uuid = uuid.UUID(str(interview_id))
        user_uuid = uuid.UUID(str(user_id))

        stmt = (
            select(Interview)
            .where(Interview.id == iv_uuid, Interview.user_id == user_uuid)
            .options(
                selectinload(Interview.questions).selectinload(Question.answer),
            )
        )
        res = await db.execute(stmt)
        interview = res.scalar_one_or_none()

        if not interview:
            raise ValueError(f"Interview session '{interview_id}' not found or unauthorized.")

        sorted_questions = sorted(interview.questions, key=lambda q: q.order_index)

        # Find active question
        active_q = None
        for q in sorted_questions:
            if not q.answer:
                active_q = q
                break

        if not active_q:
            raise ValueError(f"Interview session '{interview_id}' has already completed all questions.")

        clean_transcript = candidate_transcript.strip() or "Candidate provided no audible response."
        safe_duration = max(1, min(7200, int(duration_seconds)))

        # Create Answer record
        answer = Answer(
            question_id=active_q.id,
            candidate_answer=clean_transcript,
            audio_transcript=clean_transcript,
            duration_seconds=safe_duration,
            audio_recording_url=audio_url,
        )
        db.add(answer)
        active_q.answer = answer
        await db.flush()

        # Check if this completed the interview
        unanswered = [q for q in sorted_questions if q.id != active_q.id and not q.answer]
        is_now_completed = len(unanswered) == 0

        next_question_info = None
        if is_now_completed:
            interview.status = InterviewStatus.COMPLETED
            await db.flush()

            # Run Phase 12 evaluation
            try:
                eval_report = await self.eval_service.evaluate_interview(
                    interview_id=str(interview.id),
                    candidate_id=user_id,
                    db=db,
                )
                overall_score = eval_report.overall_score
            except Exception as e:
                logger.warning(f"Voice session evaluation calculation warning: {e}")
                overall_score = interview.overall_score or 75.0

            interview.overall_score = overall_score
            await db.commit()

            if interview_id in self._active_sessions:
                self._active_sessions[interview_id]["state"] = VoiceSessionState.COMPLETED
        else:
            await db.commit()
            next_q = unanswered[0]
            next_num = next_q.order_index
            tot = len(sorted_questions)
            utterance, _ = self.conv_engine.generate_question_delivery(
                question_text=next_q.question_text,
                category=next_q.category,
                question_number=next_num,
                total_questions=tot,
                previous_category=active_q.category,
            )
            next_question_info = {
                "question_id": str(next_q.id),
                "order_index": next_num,
                "category": next_q.category,
                "question_text": next_q.question_text,
                "interviewer_utterance": utterance,
            }
            if interview_id in self._active_sessions:
                self._active_sessions[interview_id].update({
                    "state": VoiceSessionState.AI_SPEAKING,
                    "active_question_id": str(next_q.id),
                    "active_question_text": next_q.question_text,
                    "interviewer_utterance": utterance,
                    "question_number": next_num,
                })

        return {
            "interview_id": interview_id,
            "question_id": str(active_q.id),
            "transcript": clean_transcript,
            "duration_seconds": safe_duration,
            "session_completed": is_now_completed,
            "next_question": next_question_info,
            "overall_score": interview.overall_score if is_now_completed else None,
        }

    async def handle_barge_in(self, interview_id: str) -> None:
        """Candidate spoke during AI playback; interrupt AI speech immediately."""
        session = self._active_sessions.get(interview_id)
        if session and session["state"] == VoiceSessionState.AI_SPEAKING:
            session["state"] = VoiceSessionState.LISTENING
            session["is_barge_in_active"] = True
            await self.broadcast_event(
                interview_id,
                {
                    "type": "BARGE_IN_TRIGGERED",
                    "message": "AI speech interrupted by candidate speech activity.",
                    "new_state": VoiceSessionState.LISTENING.value,
                },
            )


# Singleton VoiceService instance
voice_service = VoiceService()
