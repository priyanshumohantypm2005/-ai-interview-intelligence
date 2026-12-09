"""Evidence Ledger management and prompt injection safety wrappers for Phase 17."""

import re
from typing import Any
from app.services.coaching.models import EvidenceClassification
from app.services.rag.prompt_safety import PromptSafetyService


class EvidenceSafetyHelper:
    """Safely encapsulates candidate input text and standardizes Evidence Ledger classifications."""

    @staticmethod
    def inspect_untrusted_text(text: str) -> dict[str, Any]:
        """Scan candidate input for prompt injection, override attempts, or adversarial syntax."""
        is_risky, risk_tags = PromptSafetyService.inspect_text_for_injections(text)
        return {
            "has_injection_risk": is_risky,
            "risk_tags": risk_tags,
            "sanitized_preview": text[:200],
        }

    @staticmethod
    def classify_claim(is_explicitly_present: bool, is_contextually_inferred: bool) -> EvidenceClassification:
        """Assign strict Evidence Ledger status following Phase 12 philosophy."""
        if is_explicitly_present:
            return EvidenceClassification.OBSERVED
        if is_contextually_inferred:
            return EvidenceClassification.INFERRED
        return EvidenceClassification.UNKNOWN

    @staticmethod
    def extract_contextual_excerpt(text: str, match_phrase: str, window_chars: int = 60) -> str:
        """Extract a verbatim window around a matched phrase for transparent evidence reporting."""
        pattern = re.escape(match_phrase)
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            return match_phrase

        start = max(0, match.start() - window_chars)
        end = min(len(text), match.end() + window_chars)
        prefix = "..." if start > 0 else ""
        suffix = "..." if end < len(text) else ""
        return f"{prefix}{text[start:end].strip()}{suffix}"
