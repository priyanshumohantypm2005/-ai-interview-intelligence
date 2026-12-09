import logging
import os
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

logger = logging.getLogger("ai_interview_intelligence.audio_storage")


class BaseAudioStorageProvider(ABC):
    """Abstract interface for audio recording persistence and URL generation."""

    @abstractmethod
    async def save_audio(
        self,
        interview_id: uuid.UUID,
        question_id: uuid.UUID,
        audio_bytes: bytes,
        content_type: str = "audio/webm",
    ) -> str | None:
        """Persist audio recording bytes and return an accessible URI/key, or None if disabled."""
        pass

    @abstractmethod
    async def get_audio_url(self, file_key: str) -> str | None:
        """Resolve public or signed access URL for stored audio."""
        pass

    @abstractmethod
    async def delete_audio(self, file_key: str) -> bool:
        """Remove audio asset."""
        pass


class NullAudioStorageProvider(BaseAudioStorageProvider):
    """Default zero-dependency audio storage provider when external blob storage is unconfigured."""

    async def save_audio(
        self,
        interview_id: uuid.UUID,
        question_id: uuid.UUID,
        audio_bytes: bytes,
        content_type: str = "audio/webm",
    ) -> str | None:
        """No-op persistence; transcripts are preserved while raw audio URL remains None."""
        logger.debug("Audio upload received for interview %s; NullAudioStorageProvider active.", interview_id)
        return None

    async def get_audio_url(self, file_key: str) -> str | None:
        return None

    async def delete_audio(self, file_key: str) -> bool:
        return True


class LocalAudioStorageProvider(BaseAudioStorageProvider):
    """Filesystem-backed audio storage provider for local development or on-prem environments."""

    def __init__(self, base_dir: str = "uploads/audio") -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    async def save_audio(
        self,
        interview_id: uuid.UUID,
        question_id: uuid.UUID,
        audio_bytes: bytes,
        content_type: str = "audio/webm",
    ) -> str | None:
        try:
            ext = ".webm" if "webm" in content_type else ".wav" if "wav" in content_type else ".mp3"
            filename = f"{interview_id}_{question_id}_{uuid.uuid4().hex[:8]}{ext}"
            target_path = self.base_dir / filename
            target_path.write_bytes(audio_bytes)
            logger.info("Saved audio recording to %s (%d bytes)", target_path, len(audio_bytes))
            return f"/api/v1/media/audio/{filename}"
        except Exception as e:
            logger.warning("Failed to save audio to local disk: %s", e)
            return None

    async def get_audio_url(self, file_key: str) -> str | None:
        return file_key

    async def delete_audio(self, file_key: str) -> bool:
        try:
            filename = Path(file_key).name
            target_path = self.base_dir / filename
            if target_path.exists():
                target_path.unlink()
                return True
            return False
        except Exception:
            return False
