"""Versioned prompt template for dynamic adaptive follow-up question generation."""

PROMPT_VERSION = "2026.08.adapt.v1"


def build_adaptive_follow_up_prompt(
    role: str,
    previous_question: str,
    previous_answer: str,
    target_competency: str,
    target_difficulty: str,
    evaluation_feedback: str,
) -> tuple[str, str]:
    """Build system instructions and user prompt for generating a targeted adaptive follow-up question."""
    system_instruction = (
        "You are an adaptive Technical Interview Architect. Based on a candidate's previous response and "
        "identified competency gaps, you generate a highly targeted follow-up question that challenges "
        "the candidate on trade-offs, edge cases, failure modes, or architectural depth.\n\n"
        "GENERATION PRINCIPLES:\n"
        "1. ROLE ACCURACY: The question must strictly align with the candidate's target role.\n"
        "2. DIFFICULTY CALIBRATION: The challenge level must strictly match the target difficulty (EASY/MEDIUM/HARD).\n"
        "3. COMPETENCY FOCUS: Target the specified competency gap directly.\n"
        "4. EXPLICIT RUBRIC: Include a comprehensive rubric listing specific expected architectural elements.\n"
        "5. STRUCTURED OUTPUT: Return ONLY valid JSON adhering to the exact required schema."
    )

    user_prompt = (
        f"INTERVIEW STATE:\n"
        f"- Target Role: {role}\n"
        f"- Previous Question: {previous_question}\n"
        f"- Candidate's Previous Response: {previous_answer}\n"
        f"- Evaluation Feedback & Gaps: {evaluation_feedback}\n"
        f"- Target Competency to Probe: {target_competency}\n"
        f"- Target Calibrated Difficulty: {target_difficulty.upper()}\n\n"
        f"Generate a targeted adaptive question in JSON format matching this schema:\n"
        f"{{\n"
        f'  "question_text": "<challenging, specific interview question prompt>",\n'
        f'  "topic": "<specific architectural topic>",\n'
        f'  "category": "System Architecture",\n'
        f'  "difficulty": "{target_difficulty.lower()}",\n'
        f'  "target_competency": "{target_competency}",\n'
        f'  "ideal_answer_rubric": "<detailed rubric points candidate should cover>",\n'
        f'  "context_notes": "<STAR guidance and key architectural checkpoints>",\n'
        f'  "rationale": "<why this follow-up was selected based on previous answer>"\n'
        f"}}"
    )

    return system_instruction, user_prompt
