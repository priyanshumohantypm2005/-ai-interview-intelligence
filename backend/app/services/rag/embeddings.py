import abc
import hashlib
import logging
import math
import re
from typing import Sequence

import httpx

from app.core.config import Settings, get_settings
from app.services.ai.errors import AIProviderError, AIRateLimitError, AITimeoutError

logger = logging.getLogger(__name__)


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Compute cosine similarity between two numeric vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0

    dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))

    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    return max(0.0, min(1.0, dot_product / (norm_a * norm_b)))


class BaseEmbeddingProvider(abc.ABC):
    """Abstract interface for dense semantic embedding providers."""

    @abc.abstractmethod
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate embedding vectors for a batch of text chunks."""
        raise NotImplementedError

    @abc.abstractmethod
    async def embed_query(self, text: str) -> list[float]:
        """Generate embedding vector for a search query."""
        raise NotImplementedError


class DeterministicEmbeddingProvider(BaseEmbeddingProvider):
    """High-quality deterministic semantic embedding provider using token-hashing & n-gram distributions.
    
    Generates unit-normalized 128-dimensional dense vectors where dot product directly models
    token, keyword, and subword overlap without requiring network calls.
    """

    DIMENSIONS = 128

    def _text_to_vector(self, text: str) -> list[float]:
        if not text.strip():
            return [0.0] * self.DIMENSIONS

        vector = [0.0] * self.DIMENSIONS
        tokens = re.findall(r"\b[a-zA-Z0-9_-]+\b", text.lower())

        if not tokens:
            return [0.0] * self.DIMENSIONS

        for token in tokens:
            # Hash token to primary dimension
            h = int(hashlib.sha256(token.encode("utf-8")).hexdigest(), 16)
            idx = h % self.DIMENSIONS
            weight = 1.0 + (len(token) / 10.0)
            vector[idx] += weight

            # Subword bi-grams for morphological similarity
            if len(token) > 3:
                for i in range(len(token) - 2):
                    sub = token[i : i + 3]
                    sub_h = int(hashlib.md5(sub.encode("utf-8")).hexdigest(), 16)
                    vector[sub_h % self.DIMENSIONS] += 0.35

        # L2-normalize vector to unit length
        magnitude = math.sqrt(sum(v * v for v in vector))
        if magnitude > 0:
            vector = [v / magnitude for v in vector]

        return vector

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._text_to_vector(t) for t in texts]

    async def embed_query(self, text: str) -> list[float]:
        return self._text_to_vector(text)


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    """OpenAI Embeddings API client (text-embedding-3-small)."""

    def __init__(self, api_key: str, model: str = "text-embedding-3-small", timeout: float = 8.0) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        url = "https://api.openai.com/v1/embeddings"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {"input": texts, "model": self.model}

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                items = sorted(data["data"], key=lambda x: x["index"])
                return [item["embedding"] for item in items]
        except httpx.TimeoutException as e:
            raise AITimeoutError(f"OpenAI embedding timeout: {e}", provider="openai") from e
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                raise AIRateLimitError("OpenAI embedding rate limit exceeded", provider="openai") from e
            raise AIProviderError(f"OpenAI embedding HTTP {e.response.status_code}: {e.response.text}", provider="openai") from e
        except Exception as e:
            raise AIProviderError(f"OpenAI embedding failure: {e}", provider="openai") from e

    async def embed_query(self, text: str) -> list[float]:
        results = await self.embed_texts([text])
        return results[0] if results else []


class GeminiEmbeddingProvider(BaseEmbeddingProvider):
    """Google Gemini Embeddings REST API client."""

    def __init__(self, api_key: str, model: str = "text-embedding-004", timeout: float = 8.0) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:batchEmbedContents?key={self.api_key}"
        headers = {"Content-Type": "application/json"}
        requests = [{"model": f"models/{self.model}", "content": {"parts": [{"text": t}]}} for t in texts]

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(url, headers=headers, json={"requests": requests})
                resp.raise_for_status()
                data = resp.json()
                return [entry["values"] for entry in data.get("embeddings", [])]
        except httpx.TimeoutException as e:
            raise AITimeoutError(f"Gemini embedding timeout: {e}", provider="gemini") from e
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                raise AIRateLimitError("Gemini embedding rate limit exceeded", provider="gemini") from e
            raise AIProviderError(f"Gemini embedding HTTP {e.response.status_code}: {e.response.text}", provider="gemini") from e
        except Exception as e:
            raise AIProviderError(f"Gemini embedding failure: {e}", provider="gemini") from e

    async def embed_query(self, text: str) -> list[float]:
        results = await self.embed_texts([text])
        return results[0] if results else []


class EmbeddingService:
    """Factory and coordinator for text and query embeddings."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.provider = self._resolve_provider()

    def _resolve_provider(self) -> BaseEmbeddingProvider:
        provider_mode = (self.settings.AI_PROVIDER or "auto").lower()
        if provider_mode == "deterministic":
            return DeterministicEmbeddingProvider()

        if (provider_mode == "openai" or provider_mode == "auto") and self.settings.OPENAI_API_KEY:
            return OpenAIEmbeddingProvider(
                api_key=self.settings.OPENAI_API_KEY,
                timeout=self.settings.AI_REQUEST_TIMEOUT_SECONDS,
            )

        if (provider_mode == "gemini" or provider_mode == "auto") and self.settings.GEMINI_API_KEY:
            return GeminiEmbeddingProvider(
                api_key=self.settings.GEMINI_API_KEY,
                timeout=self.settings.AI_REQUEST_TIMEOUT_SECONDS,
            )

        return DeterministicEmbeddingProvider()

    async def embed_chunks(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of chunk texts."""
        return await self.provider.embed_texts(texts)

    async def embed_query(self, query: str) -> list[float]:
        """Embed a search query."""
        return await self.provider.embed_query(query)
