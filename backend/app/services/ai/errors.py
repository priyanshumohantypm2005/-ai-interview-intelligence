"""Exceptions for the AI provider and LLM integration subsystem."""


class AIProviderError(Exception):
    """Base exception for all AI provider errors."""

    def __init__(self, message: str, provider: str = "unknown", retryable: bool = False) -> None:
        super().__init__(message)
        self.message = message
        self.provider = provider
        self.retryable = retryable


class AITimeoutError(AIProviderError):
    """Raised when an external LLM request exceeds configured timeout budget."""

    def __init__(self, message: str = "AI request timed out", provider: str = "unknown") -> None:
        super().__init__(message=message, provider=provider, retryable=True)


class AIRateLimitError(AIProviderError):
    """Raised when an external LLM provider responds with HTTP 429 Rate Limit."""

    def __init__(self, message: str = "AI provider rate limit exceeded", provider: str = "unknown") -> None:
        super().__init__(message=message, provider=provider, retryable=True)


class AIValidationError(AIProviderError):
    """Raised when an LLM response fails structured JSON or Pydantic validation."""

    def __init__(self, message: str = "AI response failed validation", provider: str = "unknown") -> None:
        super().__init__(message=message, provider=provider, retryable=False)
