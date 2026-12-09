import asyncio
import json
import logging
import os
import re
import time
from typing import Any, Type, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings
from app.services.ai.errors import (
    AIProviderError,
    AIRateLimitError,
    AITimeoutError,
    AIValidationError,
)
from app.services.ai.models import AIUsageMetrics

logger = logging.getLogger("ai_interview_intelligence.ai_client")

T = TypeVar("T", bound=BaseModel)


class AIClient:
    """Production-grade asynchronous HTTP client for LLM providers (OpenAI & Gemini) with retries and structured validation."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.openai_api_key = self.settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        self.gemini_api_key = self.settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
        self.openai_model = self.settings.OPENAI_MODEL or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.gemini_model = self.settings.GEMINI_MODEL or os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        self.timeout_seconds = self.settings.AI_REQUEST_TIMEOUT_SECONDS
        self.max_retries = self.settings.AI_MAX_RETRIES
        self.temperature = self.settings.AI_TEMPERATURE
        self.max_tokens = self.settings.AI_MAX_TOKENS

    def has_active_provider(self) -> bool:
        """Check if at least one valid external LLM API key is configured."""
        provider_mode = (self.settings.AI_PROVIDER or "auto").lower()
        if provider_mode == "deterministic":
            return False
        if provider_mode == "openai":
            return bool(self.openai_api_key)
        if provider_mode == "gemini":
            return bool(self.gemini_api_key)
        return bool(self.openai_api_key or self.gemini_api_key)

    def get_selected_provider(self) -> str:
        """Resolve active AI provider identifier."""
        provider_mode = (self.settings.AI_PROVIDER or "auto").lower()
        if provider_mode == "openai" and self.openai_api_key:
            return "openai"
        if provider_mode == "gemini" and self.gemini_api_key:
            return "gemini"
        if self.openai_api_key:
            return "openai"
        if self.gemini_api_key:
            return "gemini"
        return "deterministic"

    def _strip_markdown_json(self, raw_text: str) -> str:
        """Extract clean JSON content from potential Markdown code fences."""
        text = raw_text.strip()
        # Remove ```json ... ``` or ``` ... ```
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
        if fence_match:
            return fence_match.group(1).strip()
        return text

    async def generate_structured_output(
        self,
        system_instruction: str,
        user_prompt: str,
        schema_cls: Type[T],
        operation_name: str = "ai_operation",
    ) -> tuple[T, AIUsageMetrics]:
        """Execute LLM call with retry loop, exponential backoff, JSON cleanup, and strict Pydantic validation."""
        provider = self.get_selected_provider()
        if provider == "deterministic":
            raise AIProviderError("No active LLM API provider configured.", provider="deterministic")

        start_time = time.perf_counter()
        attempts = 0
        last_exception: Exception | None = None

        while attempts <= self.max_retries:
            attempts += 1
            try:
                raw_json_str, prompt_tok, comp_tok = await self._dispatch_provider_request(
                    provider=provider,
                    system_instruction=system_instruction,
                    user_prompt=user_prompt,
                )

                # Clean & parse JSON
                cleaned = self._strip_markdown_json(raw_json_str)
                try:
                    parsed_dict = json.loads(cleaned)
                except json.JSONDecodeError as jde:
                    raise AIValidationError(
                        f"Malformed JSON returned by {provider}: {jde}", provider=provider
                    ) from jde

                # Strict Pydantic schema validation
                try:
                    validated_obj = schema_cls.model_validate(parsed_dict)
                except ValidationError as ve:
                    raise AIValidationError(
                        f"Schema validation failed for {schema_cls.__name__}: {ve}", provider=provider
                    ) from ve

                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                metrics = AIUsageMetrics(
                    provider=provider,
                    model=self.openai_model if provider == "openai" else self.gemini_model,
                    operation=operation_name,
                    prompt_tokens=prompt_tok,
                    completion_tokens=comp_tok,
                    total_tokens=(prompt_tok + comp_tok) if (prompt_tok is not None and comp_tok is not None) else None,
                    latency_ms=round(elapsed_ms, 2),
                    success=True,
                    fallback_used=False,
                )
                logger.info(
                    "AI request '%s' succeeded on provider=%s model=%s in %.1fms (tokens: %s)",
                    operation_name,
                    provider,
                    metrics.model,
                    elapsed_ms,
                    metrics.total_tokens,
                )
                return validated_obj, metrics

            except (httpx.TimeoutException, AITimeoutError) as e:
                last_exception = AITimeoutError(f"Request timeout on {provider}", provider=provider)
                logger.warning(
                    "AI request timeout on attempt %d/%d for '%s': %s",
                    attempts,
                    self.max_retries + 1,
                    operation_name,
                    e,
                )
            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code
                if status_code == 429:
                    last_exception = AIRateLimitError(f"Rate limit exceeded (429) on {provider}", provider=provider)
                    logger.warning("AI rate limit hit (429) on attempt %d/%d for '%s'", attempts, self.max_retries + 1, operation_name)
                elif status_code >= 500:
                    last_exception = AIProviderError(f"Provider server error ({status_code}) on {provider}", provider=provider, retryable=True)
                    logger.warning("AI provider server error (%d) on attempt %d/%d", status_code, attempts, self.max_retries + 1)
                else:
                    # Non-retryable HTTP error (400, 401, 403)
                    raise AIProviderError(f"Provider HTTP error {status_code}: {e.response.text}", provider=provider) from e
            except AIValidationError as e:
                # Don't retry on structural validation errors
                raise e
            except Exception as e:
                last_exception = AIProviderError(f"Unexpected AI error: {e}", provider=provider, retryable=False)
                logger.warning("Unexpected error during AI call on attempt %d/%d: %s", attempts, self.max_retries + 1, e)

            # Exponential backoff before next attempt
            if attempts <= self.max_retries:
                backoff_delay = 0.4 * (2 ** (attempts - 1))
                await asyncio.sleep(backoff_delay)

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        logger.error("All %d AI attempts exhausted for '%s' on %s. Raising error for fallback.", attempts, operation_name, provider)
        raise last_exception or AIProviderError("AI request failed after retries.", provider=provider)

    async def _dispatch_provider_request(
        self,
        provider: str,
        system_instruction: str,
        user_prompt: str,
    ) -> tuple[str, int | None, int | None]:
        """Dispatch HTTP request to OpenAI or Gemini endpoints."""
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            if provider == "openai":
                return await self._call_openai(client, system_instruction, user_prompt)
            elif provider == "gemini":
                return await self._call_gemini(client, system_instruction, user_prompt)
            raise AIProviderError(f"Unsupported AI provider: {provider}", provider=provider)

    async def _call_openai(
        self,
        client: httpx.AsyncClient,
        system_instruction: str,
        user_prompt: str,
    ) -> tuple[str, int | None, int | None]:
        """Call OpenAI Chat Completions API."""
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openai_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.openai_model,
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        prompt_tok = usage.get("prompt_tokens")
        comp_tok = usage.get("completion_tokens")
        return content, prompt_tok, comp_tok

    async def _call_gemini(
        self,
        client: httpx.AsyncClient,
        system_instruction: str,
        user_prompt: str,
    ) -> tuple[str, int | None, int | None]:
        """Call Google Gemini GenerateContent REST API."""
        model = self.gemini_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={self.gemini_api_key}"
        headers = {"Content-Type": "application/json"}
        payload = {
            "systemInstruction": {
                "parts": [{"text": system_instruction}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_prompt}],
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": self.temperature,
                "maxOutputTokens": self.max_tokens,
            },
        }

        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

        content = data["candidates"][0]["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})
        prompt_tok = usage.get("promptTokenCount")
        comp_tok = usage.get("candidatesTokenCount")
        return content, prompt_tok, comp_tok
