"""API Endpoints and WebSocket Gateway for Phase 16: Voice Interview & Speech Intelligence System."""

import base64
import json
import logging
import uuid
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.db.dependencies import get_db
from app.db.models.interview import Interview
from app.db.models.user import User
from app.db.session import get_session_factory
from app.db.types import InterviewMode
from app.dependencies.auth import get_current_user
from app.schemas.common import APIResponse
from app.schemas.voice import (
    SynthesizeAudioRequest,
    SynthesizeAudioResponse,
    TranscribeAudioRequest,
    TranscribeAudioResponse,
    VoiceSessionStatusResponse,
    VoiceTurnSubmitRequest,
    VoiceTurnSubmitResponse,
    WordTimestamp,
)
from app.services.voice.models import AudioFormat, VoicePersona, VoiceSessionState
from app.services.voice.voice_service import voice_service

logger = logging.getLogger("ai_interview_intelligence.voice_api")
settings = get_settings()

router = APIRouter(prefix="/voice", tags=["Voice Interview & Speech Intelligence"])


@router.post(
    "/transcribe",
    response_model=APIResponse[TranscribeAudioResponse],
    summary="Transcribe Spoken Audio",
    description="Convert binary base64 audio payload into textual transcript with confidence score.",
)
async def transcribe_audio(
    payload: TranscribeAudioRequest,
    current_user: User = Depends(get_current_user),
) -> APIResponse[TranscribeAudioResponse]:
    """Transcribe audio payload via pluggable STT engine."""
    try:
        raw_audio = base64.b64decode(payload.audio_base64, validate=True)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid base64 encoding in audio_base64 payload.",
        )

    if len(raw_audio) > settings.VOICE_MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Audio payload exceeds maximum size limit of {settings.VOICE_MAX_AUDIO_BYTES} bytes.",
        )

    fmt = AudioFormat(payload.audio_format.lower()) if payload.audio_format.lower() in [f.value for f in AudioFormat] else AudioFormat.WAV

    try:
        res = await voice_service.transcribe_audio_chunk(
            audio_data=raw_audio,
            audio_format=fmt,
            expected_context=payload.expected_context,
        )
        return APIResponse(
            success=True,
            data=TranscribeAudioResponse(
                transcript=res.transcript,
                confidence=res.confidence,
                word_count=res.word_count,
                duration_seconds=res.duration_seconds,
                language=res.language,
                words=[
                    WordTimestamp(
                        word=w["word"],
                        start=w["start"],
                        end=w["end"],
                        confidence=w["confidence"],
                    )
                    for w in res.words
                ],
            ),
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Transcription failure: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Speech transcription processing failed.",
        )


@router.post(
    "/synthesize",
    response_model=APIResponse[SynthesizeAudioResponse],
    summary="Synthesize Text to Speech Audio",
    description="Convert text into spoken audio WAV stream and Base64 format.",
)
async def synthesize_speech(
    payload: SynthesizeAudioRequest,
    current_user: User = Depends(get_current_user),
) -> APIResponse[SynthesizeAudioResponse]:
    """Synthesize text into WAV speech audio via pluggable TTS engine."""
    try:
        res = await voice_service.synthesize_speech(
            text=payload.text,
            persona=payload.persona,
            speed=payload.speed,
        )
        return APIResponse(
            success=True,
            data=SynthesizeAudioResponse(
                audio_base64=res.audio_base64,
                format=res.format,
                sample_rate=res.sample_rate,
                duration_seconds=res.duration_seconds,
                text=res.text,
                voice_persona=res.voice_persona,
            ),
        )
    except Exception as e:
        logger.error(f"Synthesis failure: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Text-to-speech audio synthesis failed.",
        )


@router.get(
    "/sessions/{interview_id}/status",
    response_model=APIResponse[VoiceSessionStatusResponse],
    summary="Get Voice Session Status",
    description="Retrieve live voice session state, active question audio phrasing, and turns completed.",
)
async def get_voice_session_status(
    interview_id: str,
    persona: str = Query(VoicePersona.NEUTRAL.value, description="Interviewer vocal persona"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[VoiceSessionStatusResponse]:
    """Retrieve or initialize status of an authenticated candidate voice session."""
    try:
        status_data = await voice_service.get_or_initialize_session(
            interview_id=interview_id,
            user_id=str(current_user.id),
            db=db,
            persona=persona,
        )
        return APIResponse(
            success=True,
            data=VoiceSessionStatusResponse(
                interview_id=status_data.interview_id,
                state=status_data.state,
                question_number=status_data.question_number,
                total_questions=status_data.total_questions,
                active_question_id=status_data.active_question_id,
                active_question_text=status_data.active_question_text,
                interviewer_utterance=status_data.interviewer_utterance,
                is_barge_in_active=status_data.is_barge_in_active,
                persona=status_data.persona,
                turns_completed=status_data.turns_completed,
                session_completed=status_data.session_completed,
            ),
        )
    except ValueError as e:
        if "not found or unauthorized" in str(e).lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Voice session status error: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post(
    "/sessions/{interview_id}/turn",
    response_model=APIResponse[VoiceTurnSubmitResponse],
    summary="Submit Voice Turn",
    description="Submit candidate transcribed response for the active voice question and advance.",
)
async def submit_voice_turn(
    interview_id: str,
    payload: VoiceTurnSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[VoiceTurnSubmitResponse]:
    """Submit candidate voice answer, persist, evaluate, and return next turn."""
    try:
        result = await voice_service.submit_voice_turn(
            interview_id=interview_id,
            user_id=str(current_user.id),
            candidate_transcript=payload.candidate_transcript,
            duration_seconds=payload.duration_seconds,
            audio_url=payload.audio_url,
            db=db,
        )
        return APIResponse(success=True, data=VoiceTurnSubmitResponse(**result))
    except ValueError as e:
        if "not found or unauthorized" in str(e).lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Voice turn submission failed: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# ==============================================================================
# WebSocket Full-Duplex Audio Streaming Handler
# ==============================================================================

@router.websocket("/ws/{interview_id}")
async def voice_websocket_endpoint(
    websocket: WebSocket,
    interview_id: str,
    token: str | None = Query(None),
) -> None:
    """Full-duplex WebSocket stream for real-time speech, audio chunks, and turn orchestration.
    
    Authentication is performed via JWT query parameter '?token=<jwt>'.
    Enforces candidate ownership and 'voice' interview mode.
    """
    # 1. Authenticate WebSocket Handshake
    jwt_token = token
    if not jwt_token:
        # Fallback to Authorization header if present
        auth_header = websocket.headers.get("Authorization") or websocket.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            jwt_token = auth_header[7:]

    if not jwt_token:
        logger.warning("Voice WebSocket connection rejected: Missing JWT token.")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        payload = decode_access_token(jwt_token, settings=settings)
        user_uuid_str = payload.get("sub")
        if not user_uuid_str:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        user_uuid = uuid.UUID(str(user_uuid_str))
        iv_uuid = uuid.UUID(str(interview_id))
    except Exception as e:
        logger.warning(f"Voice WebSocket token validation error: {e}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # 2. Verify Interview Ownership and Voice Mode in Database
    session_factory = get_session_factory()
    async with session_factory() as db:
        stmt = (
            select(Interview)
            .where(Interview.id == iv_uuid, Interview.user_id == user_uuid)
            .options(selectinload(Interview.questions).selectinload(Question.answer))
        )
        res = await db.execute(stmt)
        interview = res.scalar_one_or_none()
        if not interview or interview.interview_mode != InterviewMode.VOICE:
            logger.warning(f"Voice WebSocket rejected for interview {interview_id}: Access denied or not voice mode.")
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        # Fetch initial session state
        try:
            initial_status = await voice_service.get_or_initialize_session(
                interview_id=interview_id,
                user_id=str(user_uuid),
                db=db,
            )
        except Exception:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

    # 3. Accept WebSocket and Register Connection
    await websocket.accept()
    voice_service.register_connection(interview_id, websocket)
    logger.info(f"Voice WebSocket connected for interview '{interview_id}', user '{user_uuid}'")

    # Send initial session state event
    await websocket.send_json({
        "type": "SESSION_STATE",
        "state": initial_status.state.value,
        "question_number": initial_status.question_number,
        "total_questions": initial_status.total_questions,
        "active_question_id": initial_status.active_question_id,
        "active_question_text": initial_status.active_question_text,
        "interviewer_utterance": initial_status.interviewer_utterance,
        "is_barge_in_active": initial_status.is_barge_in_active,
        "persona": initial_status.persona,
        "session_completed": initial_status.session_completed,
    })

    # Buffer for active turn audio
    audio_buffer = bytearray()

    try:
        while True:
            # Receive text or binary frame
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                break

            # Handle text frame
            if "text" in message and message["text"]:
                try:
                    data = json.loads(message["text"])
                    event_type = data.get("type", "").upper()

                    if event_type == "PING":
                        await websocket.send_json({"type": "PONG", "timestamp": data.get("timestamp")})

                    elif event_type == "BARGE_IN":
                        await voice_service.handle_barge_in(interview_id)

                    elif event_type == "START_RECORDING":
                        audio_buffer.clear()
                        session = voice_service._active_sessions.get(interview_id)
                        if session:
                            session["state"] = VoiceSessionState.LISTENING
                        await voice_service.broadcast_event(
                            interview_id,
                            {"type": "SESSION_STATE", "state": VoiceSessionState.LISTENING.value},
                        )

                    elif event_type == "STOP_RECORDING":
                        session = voice_service._active_sessions.get(interview_id)
                        if session:
                            session["state"] = VoiceSessionState.PROCESSING
                        await voice_service.broadcast_event(
                            interview_id,
                            {"type": "SESSION_STATE", "state": VoiceSessionState.PROCESSING.value},
                        )

                        # Transcribe accumulated audio buffer
                        if len(audio_buffer) > 0:
                            transcription = await voice_service.transcribe_audio_chunk(
                                audio_data=bytes(audio_buffer),
                                audio_format=AudioFormat.WAV,
                            )
                            await websocket.send_json({
                                "type": "TRANSCRIPT_FINAL",
                                "transcript": transcription.transcript,
                                "confidence": transcription.confidence,
                                "duration_seconds": transcription.duration_seconds,
                            })

                    elif event_type == "AUDIO_CHUNK":
                        chunk_b64 = data.get("data", "")
                        if chunk_b64:
                            try:
                                chunk_bytes = base64.b64decode(chunk_b64)
                                if len(audio_buffer) + len(chunk_bytes) <= settings.VOICE_MAX_AUDIO_BYTES:
                                    audio_buffer.extend(chunk_bytes)
                            except Exception:
                                pass

                    elif event_type == "SUBMIT_TURN":
                        transcript = data.get("transcript", "")
                        duration = float(data.get("duration_seconds", 5.0))
                        audio_url = data.get("audio_url")

                        async with session_factory() as db:
                            result = await voice_service.submit_voice_turn(
                                interview_id=interview_id,
                                user_id=str(user_uuid),
                                candidate_transcript=transcript,
                                duration_seconds=duration,
                                audio_url=audio_url,
                                db=db,
                            )

                        await voice_service.broadcast_event(
                            interview_id,
                            {
                                "type": "TURN_COMPLETED",
                                "data": result,
                            },
                        )

                except json.JSONDecodeError:
                    await websocket.send_json({"type": "ERROR", "message": "Malformed JSON message frame."})

            # Handle binary frame
            elif "bytes" in message and message["bytes"]:
                chunk = message["bytes"]
                if len(audio_buffer) + len(chunk) <= settings.VOICE_MAX_AUDIO_BYTES:
                    audio_buffer.extend(chunk)

    except WebSocketDisconnect:
        logger.info(f"Voice WebSocket disconnected for interview '{interview_id}'")
    except Exception as e:
        logger.error(f"Voice WebSocket error for interview '{interview_id}': {e}", exc_info=True)
    finally:
        voice_service.unregister_connection(interview_id, websocket)
