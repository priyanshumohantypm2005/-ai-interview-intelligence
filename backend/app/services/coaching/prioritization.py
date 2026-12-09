"""Deterministic coaching prioritization engine based on severity, frequency, recency, and relevance."""

from app.services.coaching.models import CoachingPriorityLevel


class CoachingPrioritizer:
    """Calculates deterministic recommendation priority scores without arbitrary ordering."""

    @staticmethod
    def calculate_priority(
        severity: float,       # 1.0 (minor) to 3.0 (critical gap impacting hiring decision)
        frequency: int,        # 1 to 10 (occurrences across answers and interviews)
        recency: float,        # 0.5 (older interview) to 1.0 (latest interview response)
        interview_relevance: float = 1.0,  # 1.0 (standard) to 1.5 (directly matches target role key requirement)
    ) -> tuple[float, CoachingPriorityLevel]:
        """Compute normalized 0-100 priority score: Severity x Frequency x Recency x Relevance."""
        # Raw composite calculation
        # Max theoretical raw: 3.0 * 5 * 1.0 * 1.5 = 22.5
        capped_freq = min(5, max(1, frequency))
        clamped_sev = min(3.0, max(1.0, severity))
        clamped_rec = min(1.0, max(0.5, recency))
        clamped_rel = min(1.5, max(1.0, interview_relevance))

        raw_score = clamped_sev * capped_freq * clamped_rec * clamped_rel
        max_raw = 3.0 * 5.0 * 1.0 * 1.5  # 22.5

        # Normalize to 0 - 100
        normalized_score = round(min(100.0, max(10.0, (raw_score / max_raw) * 100.0)), 1)

        # Categorize into deterministic priority levels
        if normalized_score >= 80.0:
            level = CoachingPriorityLevel.CRITICAL
        elif normalized_score >= 60.0:
            level = CoachingPriorityLevel.HIGH
        elif normalized_score >= 40.0:
            level = CoachingPriorityLevel.MEDIUM
        else:
            level = CoachingPriorityLevel.LOW

        return normalized_score, level
