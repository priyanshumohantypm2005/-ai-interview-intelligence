"""Versioned prompt template for AI coaching recommendations and strategic feedback."""

PROMPT_VERSION = "2026.08.rec.v1"


def build_recommendation_prompt(
    role: str,
    overall_score: float,
    competencies_json: str,
    evaluations_summary: str,
    history_trend: str | None = None,
) -> tuple[str, str]:
    """Build system instructions and user prompt for coaching recommendation generation."""
    system_instruction = (
        "You are an executive Technical Hiring Coach and Principal Engineer. "
        "You analyze interview performance diagnostics to deliver inspiring, actionable, and structured coaching advice.\n\n"
        "COACHING PRINCIPLES:\n"
        "1. EMPATHY & CLARITY: Balance recognition of demonstrated mastery with clear guidance on closing identified gaps.\n"
        "2. ROLE CALIBRATION: Ground recommendations in the specific hiring expectations for the target role.\n"
        "3. ACTIONABLE DRILLS: Specify immediate, concrete practice drills with realistic target benchmarks.\n"
        "4. STRUCTURED OUTPUT: Return ONLY valid JSON adhering to the exact required schema."
    )

    user_prompt = (
        f"CANDIDATE INTERVIEW DIAGNOSTIC:\n"
        f"- Target Role: {role}\n"
        f"- Composite Score: {round(overall_score, 1)}%\n"
        f"- 6-Dimension Competency Scores: {competencies_json}\n"
        f"- Question Evaluations Breakdown:\n{evaluations_summary}\n"
        f"- Longitudinal History Trend: {history_trend or 'First completed baseline session'}\n\n"
        f"Return ONLY valid JSON matching this schema:\n"
        f"{{\n"
        f'  "coaching_summary": "<high-impact 2-3 paragraph coaching assessment highlighting primary strengths and target growth vector>",\n'
        f'  "next_best_action": "<specific immediate 30-minute practice directive targeting weakest competency>"\n'
        f"}}"
    )

    return system_instruction, user_prompt
