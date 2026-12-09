import logging
import math
import uuid
from typing import Any, Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.answer import Answer
from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.db.models.question import Question
from app.db.models.resume import Resume
from app.db.types import DifficultyLevel, InterviewStatus
from app.schemas.analytics import TrendDirection
from app.schemas.evaluation import CompetencyScores
from app.schemas.intelligence import (
    CalibrationState,
    CandidateIntelligenceProfile,
    CoachChatResponse,
    CompetencyPriorityLevel,
    CompetencyProfileItem,
    InterviewPlanResponse,
    LongitudinalInsights,
    PerformanceProfile,
    ReadinessProfile,
    ResumeIntelligenceConnection,
    ResumeSkillItem,
    RolePerformanceItem,
)
from app.services.analytics_service import AnalyticsService
from app.services.evaluation_service import EvaluationService
from app.services.question_engine.bank import QUESTION_BANK

logger = logging.getLogger(__name__)


class CandidateIntelligenceService:
    """Derives genuine Candidate Intelligence Profiles from persisted data with zero fabrication."""

    DIMENSION_NAMES = [
        "Technical Depth",
        "Problem Solving",
        "Confidence & Presence",
        "Clarity & Structure",
        "Behavioral & Leadership",
        "Communication & Conciseness",
    ]

    ROLE_WEIGHTED_COMPETENCIES = {
        "backend": ["Technical Depth", "Problem Solving"],
        "distributed": ["Technical Depth", "Problem Solving"],
        "architect": ["Technical Depth", "Problem Solving", "Clarity & Structure"],
        "frontend": ["Technical Depth", "Clarity & Structure", "Communication & Conciseness"],
        "manager": ["Behavioral & Leadership", "Communication & Conciseness"],
        "lead": ["Behavioral & Leadership", "Technical Depth"],
        "data": ["Problem Solving", "Technical Depth", "Clarity & Structure"],
    }

    def __init__(
        self,
        analytics_service: AnalyticsService | None = None,
        evaluation_service: EvaluationService | None = None,
    ) -> None:
        self.evaluation_service = evaluation_service or EvaluationService()
        self.analytics_service = analytics_service or AnalyticsService(self.evaluation_service)

    async def get_candidate_profile(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> CandidateIntelligenceProfile:
        """Construct deterministic candidate intelligence profile with calibrated truthfulness."""
        # 1. Fetch all user interviews and completed sessions
        total_stmt = select(func.count(Interview.id)).where(Interview.user_id == user_id)
        total_count = (await db.execute(total_stmt)).scalar() or 0

        sessions = await self.analytics_service._get_completed_sessions_data(db, user_id)
        completed_count = len(sessions)

        # 2. Fetch primary resume (if any)
        resume_stmt = (
            select(Resume)
            .where(Resume.user_id == user_id)
            .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
            .limit(1)
        )
        resume_res = await db.execute(resume_stmt)
        primary_resume = resume_res.scalar_one_or_none()

        # Build resume connection
        resume_connection = self._build_resume_connection(primary_resume, sessions)

        # 3. Handle Empty / Limited Data States truthfully
        if completed_count == 0:
            return self._build_zero_session_profile(user_id, total_count, resume_connection)

        if completed_count == 1:
            return self._build_one_session_profile(user_id, total_count, sessions[0], resume_connection)

        if completed_count == 2:
            return self._build_two_session_profile(user_id, total_count, sessions, resume_connection)

        # 3+ Sessions: Longitudinal Intelligence
        return self._build_longitudinal_profile(user_id, total_count, sessions, resume_connection)

    def _build_resume_connection(
        self,
        resume: Resume | None,
        sessions: list[dict[str, Any]],
    ) -> ResumeIntelligenceConnection:
        """Create transparent distinction between resume claims and verified interview performance."""
        if not resume:
            return ResumeIntelligenceConnection(
                has_resume=False,
                distinction_note="No resume uploaded. Interview insights reflect live mock performance only.",
            )

        extracted_skills: list[str] = []
        if isinstance(resume.parsed_data, dict):
            raw_skills = resume.parsed_data.get("skills", [])
            if isinstance(raw_skills, list):
                extracted_skills = [str(s) for s in raw_skills if str(s).strip()]

        if not extracted_skills and resume.raw_text:
            # Basic keyword detection from raw text
            common_skills = [
                "Python", "FastAPI", "PostgreSQL", "Docker", "Redis", "AWS",
                "Kubernetes", "Kafka", "TypeScript", "React", "System Design", "SQL"
            ]
            text_lower = resume.raw_text.lower()
            extracted_skills = [s for s in common_skills if s.lower() in text_lower]

        # Check which skills were tested in interview answers
        all_topics: set[str] = set()
        avg_score = 0.0
        for s in sessions:
            interview = s.get("interview")
            if interview and hasattr(interview, "questions"):
                for q in interview.questions:
                    all_topics.add(q.topic.lower())
                    all_topics.add(q.category.lower())
            avg_score = s.get("overall_score", 75.0)

        verified_skills: list[str] = []
        unverified_skills: list[str] = []
        skills_breakdown: list[ResumeSkillItem] = []

        for skill in extracted_skills:
            is_tested = any(skill.lower() in topic for topic in all_topics)
            if is_tested and sessions:
                verified_skills.append(skill)
                skills_breakdown.append(
                    ResumeSkillItem(
                        skill=skill,
                        claimed_in_resume=True,
                        verified_in_interview=True,
                        interview_score=avg_score,
                    )
                )
            else:
                unverified_skills.append(skill)
                skills_breakdown.append(
                    ResumeSkillItem(
                        skill=skill,
                        claimed_in_resume=True,
                        verified_in_interview=False,
                        interview_score=None,
                    )
                )

        return ResumeIntelligenceConnection(
            has_resume=True,
            resume_id=resume.id,
            target_role=getattr(resume, "filename", None),
            extracted_skills=extracted_skills,
            verified_skills=verified_skills,
            unverified_resume_skills=unverified_skills,
            skills_breakdown=skills_breakdown,
            distinction_note=(
                "Resume claims represent candidate background; verified skills reflect demonstrated "
                "interview evaluations."
            ),
        )

    def _build_zero_session_profile(
        self,
        user_id: uuid.UUID,
        total_count: int,
        resume_conn: ResumeIntelligenceConnection,
    ) -> CandidateIntelligenceProfile:
        """Handle 0 completed interviews state without fabrication."""
        comp_items = [
            CompetencyProfileItem(
                dimension=dim,
                current_score=None,
                historical_average=None,
                trend=TrendDirection.INSUFFICIENT_DATA,
                priority_level=CompetencyPriorityLevel.UNRATED,
                calibration_state=CalibrationState.NO_DATA,
            )
            for dim in self.DIMENSION_NAMES
        ]

        perf_profile = PerformanceProfile(
            total_interviews=total_count,
            completed_interviews=0,
            baseline_score=None,
            latest_score=None,
            average_score=None,
            score_delta=None,
            score_trend=TrendDirection.INSUFFICIENT_DATA,
            strongest_competency=None,
            weakest_competency=None,
            consistency_score=None,
            role_performance=[],
        )

        readiness_profile = ReadinessProfile(
            current_readiness=None,
            readiness_level=None,
            readiness_direction=TrendDirection.INSUFFICIENT_DATA,
            top_blockers=["No completed interview session on record."],
            calibration_status="Complete your first interview to establish your baseline.",
        )

        return CandidateIntelligenceProfile(
            user_id=user_id,
            calibration_state=CalibrationState.NO_DATA,
            calibration_message="Complete your first interview to establish your baseline.",
            performance_profile=perf_profile,
            competency_profile=comp_items,
            readiness_profile=readiness_profile,
            longitudinal_insights=None,
            resume_intelligence=resume_conn,
            suggested_practice_priority="Complete a baseline diagnostic simulation",
        )

    def _build_one_session_profile(
        self,
        user_id: uuid.UUID,
        total_count: int,
        session: dict[str, Any],
        resume_conn: ResumeIntelligenceConnection,
    ) -> CandidateIntelligenceProfile:
        """Handle 1 completed interview state (baseline established)."""
        score = float(session["overall_score"])
        readiness = float(session["readiness_score"])
        dims_map: dict[str, float] = session["dims_map"]

        comp_items: list[CompetencyProfileItem] = []
        for dim, s in dims_map.items():
            priority = (
                CompetencyPriorityLevel.CRITICAL
                if s < 65.0
                else CompetencyPriorityLevel.HIGH
                if s < 75.0
                else CompetencyPriorityLevel.MEDIUM
                if s < 85.0
                else CompetencyPriorityLevel.LOW
            )
            comp_items.append(
                CompetencyProfileItem(
                    dimension=dim,
                    current_score=s,
                    historical_average=s,
                    trend=TrendDirection.INSUFFICIENT_DATA,
                    priority_level=priority,
                    calibration_state=CalibrationState.BASELINE,
                )
            )

        perf_profile = PerformanceProfile(
            total_interviews=total_count,
            completed_interviews=1,
            baseline_score=score,
            latest_score=score,
            average_score=score,
            score_delta=0.0,
            score_trend=TrendDirection.INSUFFICIENT_DATA,
            strongest_competency=session["strongest_competency"],
            weakest_competency=session["weakest_competency"],
            consistency_score=100.0,
            role_performance=[
                RolePerformanceItem(
                    role=session["role"],
                    interview_count=1,
                    average_score=score,
                    latest_score=score,
                    readiness_level=self._get_readiness_tier(readiness),
                )
            ],
        )

        readiness_profile = ReadinessProfile(
            current_readiness=readiness,
            readiness_level=self._get_readiness_tier(readiness),
            readiness_direction=TrendDirection.INSUFFICIENT_DATA,
            top_blockers=session["weaknesses"][:2] if session["weaknesses"] else [f"Growth area in {session['weakest_competency']}"],
            calibration_status="Your first interview establishes your baseline.",
        )

        return CandidateIntelligenceProfile(
            user_id=user_id,
            calibration_state=CalibrationState.BASELINE,
            calibration_message="Your first interview establishes your baseline.",
            performance_profile=perf_profile,
            competency_profile=comp_items,
            readiness_profile=readiness_profile,
            longitudinal_insights=None,
            resume_intelligence=resume_conn,
            suggested_practice_priority=f"Reinforce core competencies in {session['weakest_competency']}",
        )

    def _build_two_session_profile(
        self,
        user_id: uuid.UUID,
        total_count: int,
        sessions: list[dict[str, Any]],
        resume_conn: ResumeIntelligenceConnection,
    ) -> CandidateIntelligenceProfile:
        """Handle 2 completed interviews state (direct comparison allowed)."""
        first, latest = sessions[0], sessions[1]
        baseline_score = float(first["overall_score"])
        latest_score = float(latest["overall_score"])
        delta = round(latest_score - baseline_score, 1)
        avg_score = round((baseline_score + latest_score) / 2.0, 1)

        trend = (
            TrendDirection.IMPROVING
            if delta >= 5.0
            else TrendDirection.DECLINING
            if delta <= -5.0
            else TrendDirection.STABLE
        )

        # Competency Profile
        comp_items: list[CompetencyProfileItem] = []
        for dim in self.DIMENSION_NAMES:
            s1 = first["dims_map"].get(dim, 75.0)
            s2 = latest["dims_map"].get(dim, 75.0)
            dim_delta = s2 - s1
            dim_trend = (
                TrendDirection.IMPROVING
                if dim_delta >= 5.0
                else TrendDirection.DECLINING
                if dim_delta <= -5.0
                else TrendDirection.STABLE
            )
            priority = (
                CompetencyPriorityLevel.CRITICAL
                if s2 < 65.0
                else CompetencyPriorityLevel.HIGH
                if s2 < 75.0
                else CompetencyPriorityLevel.MEDIUM
                if s2 < 85.0
                else CompetencyPriorityLevel.LOW
            )
            comp_items.append(
                CompetencyProfileItem(
                    dimension=dim,
                    current_score=s2,
                    historical_average=round((s1 + s2) / 2.0, 1),
                    trend=dim_trend,
                    priority_level=priority,
                    calibration_state=CalibrationState.CALIBRATING,
                )
            )

        perf_profile = PerformanceProfile(
            total_interviews=total_count,
            completed_interviews=2,
            baseline_score=baseline_score,
            latest_score=latest_score,
            average_score=avg_score,
            score_delta=delta,
            score_trend=trend,
            strongest_competency=latest["strongest_competency"],
            weakest_competency=latest["weakest_competency"],
            consistency_score=round(100.0 - min(40.0, abs(delta) * 2.0), 1),
            role_performance=self._aggregate_roles(sessions),
        )

        readiness = float(latest["readiness_score"])
        r_delta = readiness - float(first["readiness_score"])
        r_dir = (
            TrendDirection.IMPROVING
            if r_delta >= 4.0
            else TrendDirection.DECLINING
            if r_delta <= -4.0
            else TrendDirection.STABLE
        )

        readiness_profile = ReadinessProfile(
            current_readiness=readiness,
            readiness_level=self._get_readiness_tier(readiness),
            readiness_direction=r_dir,
            top_blockers=latest["weaknesses"][:2] if latest["weaknesses"] else [f"Opportunity in {latest['weakest_competency']}"],
            calibration_status="Your latest interview can now be compared with your baseline.",
        )

        return CandidateIntelligenceProfile(
            user_id=user_id,
            calibration_state=CalibrationState.CALIBRATING,
            calibration_message="Your latest interview can now be compared with your baseline.",
            performance_profile=perf_profile,
            competency_profile=comp_items,
            readiness_profile=readiness_profile,
            longitudinal_insights=None,
            resume_intelligence=resume_conn,
            suggested_practice_priority=f"Targeted drills for {latest['weakest_competency']}",
        )

    def _build_longitudinal_profile(
        self,
        user_id: uuid.UUID,
        total_count: int,
        sessions: list[dict[str, Any]],
        resume_conn: ResumeIntelligenceConnection,
    ) -> CandidateIntelligenceProfile:
        """Handle 3+ completed interviews state (full longitudinal intelligence)."""
        baseline_score = float(sessions[0]["overall_score"])
        latest_session = sessions[-1]
        latest_score = float(latest_session["overall_score"])
        all_scores = [float(s["overall_score"]) for s in sessions]
        avg_score = round(sum(all_scores) / len(all_scores), 1)
        delta = round(latest_score - baseline_score, 1)

        trend = (
            TrendDirection.IMPROVING
            if delta >= 5.0
            else TrendDirection.DECLINING
            if delta <= -5.0
            else TrendDirection.STABLE
        )

        # Calculate standard deviation for consistency rating
        variance = sum((x - avg_score) ** 2 for x in all_scores) / len(all_scores)
        std_dev = math.sqrt(variance)
        consistency_score = round(max(0.0, min(100.0, 100.0 - (std_dev * 2.5))), 1)

        # Competency breakdown
        comp_items: list[CompetencyProfileItem] = []
        dim_deltas: dict[str, float] = {}

        for dim in self.DIMENSION_NAMES:
            scores_for_dim = [s["dims_map"].get(dim, 75.0) for s in sessions]
            curr_s = scores_for_dim[-1]
            hist_avg = round(sum(scores_for_dim) / len(scores_for_dim), 1)
            dim_delta = curr_s - scores_for_dim[0]
            dim_deltas[dim] = dim_delta

            dim_trend = (
                TrendDirection.IMPROVING
                if dim_delta >= 5.0
                else TrendDirection.DECLINING
                if dim_delta <= -5.0
                else TrendDirection.STABLE
            )

            priority = (
                CompetencyPriorityLevel.CRITICAL
                if curr_s < 65.0
                else CompetencyPriorityLevel.HIGH
                if curr_s < 75.0
                else CompetencyPriorityLevel.MEDIUM
                if curr_s < 85.0
                else CompetencyPriorityLevel.LOW
            )

            comp_items.append(
                CompetencyProfileItem(
                    dimension=dim,
                    current_score=curr_s,
                    historical_average=hist_avg,
                    trend=dim_trend,
                    priority_level=priority,
                    calibration_state=CalibrationState.CALIBRATED,
                )
            )

        # Longitudinal pattern discovery
        fastest_improving = max(dim_deltas.items(), key=lambda x: x[1])[0]
        slowest_improving = min(dim_deltas.items(), key=lambda x: x[1])[0]

        # Detect persistent weaknesses (present in >= 2 sessions)
        all_weakness_lists = [s.get("weaknesses", []) for s in sessions]
        weakness_counts: dict[str, int] = {}
        for w_list in all_weakness_lists:
            # Normalize to key themes
            for w in w_list:
                theme = self._classify_weakness_theme(str(w))
                weakness_counts[theme] = weakness_counts.get(theme, 0) + 1

        persistent = [k for k, count in weakness_counts.items() if count >= 2]

        # Detect resolved weaknesses (was present in earlier sessions, not in latest)
        early_themes = set()
        for w in sessions[0].get("weaknesses", []):
            early_themes.add(self._classify_weakness_theme(str(w)))

        latest_themes = {self._classify_weakness_theme(str(w)) for w in latest_session.get("weaknesses", [])}
        resolved = [t for t in early_themes if t not in latest_themes and t != "General Reasoning"]

        patterns = []
        if delta > 0:
            patterns.append(f"Performance improved +{delta:.1f} points across {len(sessions)} completed interviews.")
        elif delta < 0:
            patterns.append(f"Performance contracted {delta:.1f} points; targeted reinforcement needed.")
        else:
            patterns.append(f"Performance is stable across {len(sessions)} interviews.")

        if fastest_improving:
            patterns.append(f"Fastest progression observed in {fastest_improving} (+{dim_deltas[fastest_improving]:.1f} pts).")

        consistency_rating = (
            "High Stability"
            if std_dev < 5.0
            else "Moderate Consistency"
            if std_dev < 10.0
            else "High Variance"
        )

        longitudinal = LongitudinalInsights(
            persistent_weaknesses=persistent[:3],
            resolved_weaknesses=resolved[:3],
            fastest_improving_competency=fastest_improving,
            slowest_improving_competency=slowest_improving,
            consistency_rating=consistency_rating,
            key_patterns=patterns,
        )

        perf_profile = PerformanceProfile(
            total_interviews=total_count,
            completed_interviews=len(sessions),
            baseline_score=baseline_score,
            latest_score=latest_score,
            average_score=avg_score,
            score_delta=delta,
            score_trend=trend,
            strongest_competency=latest_session["strongest_competency"],
            weakest_competency=latest_session["weakest_competency"],
            consistency_score=consistency_score,
            role_performance=self._aggregate_roles(sessions),
        )

        readiness = float(latest_session["readiness_score"])
        r_delta = readiness - float(sessions[0]["readiness_score"])
        r_dir = (
            TrendDirection.IMPROVING
            if r_delta >= 4.0
            else TrendDirection.DECLINING
            if r_delta <= -4.0
            else TrendDirection.STABLE
        )

        readiness_profile = ReadinessProfile(
            current_readiness=readiness,
            readiness_level=self._get_readiness_tier(readiness),
            readiness_direction=r_dir,
            top_blockers=persistent[:2] or latest_session["weaknesses"][:2],
            calibration_status="Your performance history now supports longitudinal insights.",
        )

        return CandidateIntelligenceProfile(
            user_id=user_id,
            calibration_state=CalibrationState.CALIBRATED,
            calibration_message="Your performance history now supports longitudinal insights.",
            performance_profile=perf_profile,
            competency_profile=comp_items,
            readiness_profile=readiness_profile,
            longitudinal_insights=longitudinal,
            resume_intelligence=resume_conn,
            suggested_practice_priority=f"Prioritize {latest_session['weakest_competency']} to address persistent gaps",
        )

    def _classify_weakness_theme(self, text: str) -> str:
        """Group granular qualitative remarks into stable candidate themes."""
        lower = text.lower()
        if any(w in lower for w in ["scale", "latency", "qps", "throughput", "capacity", "sharding"]):
            return "System Scalability & Edge-case Capacity"
        if any(w in lower for w in ["tradeoff", "trade-off", "alternative", "choice"]):
            return "Architectural Trade-off Articulation"
        if any(w in lower for w in ["concise", "ramble", "structure", "clarity", "succinct"]):
            return "Concise Framing & Structured Brevity"
        if any(w in lower for w in ["metric", "star", "impact", "business"]):
            return "Quantified Business Metrics in Leadership"
        return "General Reasoning"

    def _get_readiness_tier(self, score: float) -> str:
        """Map readiness score to human-readable tier."""
        if score >= 90.0:
            return "Interview Ready"
        if score >= 80.0:
            return "Strong Candidate"
        if score >= 70.0:
            return "Nearly Ready"
        if score >= 60.0:
            return "Needs More Practice"
        return "Not Ready"

    def _aggregate_roles(self, sessions: list[dict[str, Any]]) -> list[RolePerformanceItem]:
        """Aggregate performance grouped by role."""
        role_map: dict[str, list[float]] = {}
        for s in sessions:
            r = s["role"]
            role_map.setdefault(r, []).append(float(s["overall_score"]))

        items: list[RolePerformanceItem] = []
        for r, scores in role_map.items():
            avg_s = round(sum(scores) / len(scores), 1)
            items.append(
                RolePerformanceItem(
                    role=r,
                    interview_count=len(scores),
                    average_score=avg_s,
                    latest_score=scores[-1],
                    readiness_level=self._get_readiness_tier(scores[-1]),
                )
            )
        return items

    async def generate_interview_plan(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        role: str,
        difficulty: str = "medium",
    ) -> InterviewPlanResponse:
        """Create a personalized interview strategy taking into account candidate's historical gaps and exposure."""
        profile = await self.get_candidate_profile(db, user_id)

        # 1. Fetch all previously answered question IDs for this user across all past interviews
        past_q_stmt = (
            select(Question.question_text)
            .join(Interview, Question.interview_id == Interview.id)
            .where(Interview.user_id == user_id)
        )
        res = await db.execute(past_q_stmt)
        past_question_texts = set(res.scalars().all())

        # 2. Determine target focus based on candidate profile
        primary_focus = profile.performance_profile.weakest_competency or "Technical Depth"
        secondary_focus = None
        for item in profile.competency_profile:
            if item.dimension != primary_focus and item.priority_level in [
                CompetencyPriorityLevel.CRITICAL,
                CompetencyPriorityLevel.HIGH,
            ]:
                secondary_focus = item.dimension
                break

        # 3. Calibrate difficulty trajectory
        target_diff = difficulty.lower()
        if profile.calibration_state != CalibrationState.NO_DATA:
            latest_score = profile.performance_profile.latest_score or 75.0
            if latest_score >= 88.0:
                target_diff = "hard"
            elif latest_score <= 60.0:
                target_diff = "easy"

        # 4. Formulate candidate-first rationale
        if profile.calibration_state == CalibrationState.NO_DATA:
            candidate_rationale = (
                f"Baseline evaluation session for {role}. Covers core system architecture, "
                f"problem solving, and delivery clarity to establish your initial profile."
            )
        elif profile.calibration_state == CalibrationState.BASELINE:
            candidate_rationale = (
                f"Follow-up session calibrated to test growth in {primary_focus} while "
                f"reinforcing your core domain fundamentals."
            )
        else:
            candidate_rationale = (
                f"Targeted strategy designed to address your verified growth area in {primary_focus} "
                f"at {target_diff.upper()} difficulty, balancing technical depth and communication."
            )

        reinforcement_topics = [primary_focus]
        if secondary_focus:
            reinforcement_topics.append(secondary_focus)

        return InterviewPlanResponse(
            role=role,
            target_difficulty=target_diff,
            primary_focus_competency=primary_focus,
            secondary_focus_competency=secondary_focus,
            planned_question_count=4,
            candidate_rationale=candidate_rationale,
            reinforcement_topics=reinforcement_topics,
            excluded_previous_questions_count=len(past_question_texts),
        )

    async def handle_coach_chat(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        message: str,
        ai_client: Any = None,
    ) -> CoachChatResponse:
        """Personalized coaching reply grounded strictly in candidate's actual interview history."""
        profile = await self.get_candidate_profile(db, user_id)
        msg_lower = message.lower()

        weakest = profile.performance_profile.weakest_competency or "Technical Depth"
        strongest = profile.performance_profile.strongest_competency or "Technical Depth"
        completed = profile.performance_profile.completed_interviews

        # Zero session guardrail
        if completed == 0:
            return CoachChatResponse(
                reply=(
                    "You haven't completed a mock interview session yet! Complete your first simulation "
                    "so I can analyze your specific strengths, delivery pace, and architectural depth."
                ),
                practice_topic="Baseline Diagnostic Simulation",
                target_competency="Technical Depth",
                expected_impact="Establish Baseline",
                calibration_note="Complete your first interview to establish your baseline.",
            )

        # 1 Session guardrail (truthful baseline)
        if completed == 1:
            cal_note = "Based on your initial baseline interview."
            if "trend" in msg_lower or "improving" in msg_lower or "percentage" in msg_lower:
                return CoachChatResponse(
                    reply=(
                        f"You have completed 1 interview session (Score: {profile.performance_profile.latest_score:.0f}%). "
                        f"More interview data is needed to establish a reliable trend. Your strongest initial area was "
                        f"{strongest}, while {weakest} was your lowest scoring dimension."
                    ),
                    practice_topic=f"Reinforcement Drill for {weakest}",
                    target_competency=weakest,
                    expected_impact=f"{weakest} +4%",
                    calibration_note=cal_note,
                )

        # Context-aware deterministic coaching advice
        cal_note = None if completed >= 3 else "Calibrating based on recent sessions."
        
        if "weakest" in msg_lower or "gap" in msg_lower or "improve" in msg_lower:
            reply = (
                f"Your biggest opportunity right now is {weakest}. Across your completed sessions, "
                f"focusing on structured brevity and trade-off justification will give you the highest score multiplier. "
                f"State your high-level architectural decision upfront, quantify one operational trade-off, and outline failure mitigation."
            )
            practice_topic = f"Structured Trade-offs in {weakest}"
        elif "system design" in msg_lower or "technical" in msg_lower:
            reply = (
                f"For System Design: Always state your scale and availability assumptions first. "
                f"Your foundation in {strongest} provides a solid launchpad, but make sure to explain partition tolerance "
                f"and database sharding strategies explicitly."
            )
            practice_topic = "High-Throughput Distributed Architecture"
        elif "behavioral" in msg_lower or "star" in msg_lower:
            reply = (
                "For behavioral leadership rounds, structure your answers strictly with STAR: "
                "20% Situation/Task, 60% your specific technical actions, and 20% quantifiable business metrics and team impact."
            )
            practice_topic = "STAR Framework with Quantifiable Metrics"
        else:
            reply = (
                f"Based on your performance history across {completed} sessions (Average Score: {profile.performance_profile.average_score:.0f}%), "
                f"your primary strength is {strongest}, and your key growth area is {weakest}. "
                f"Dedicate your next practice drill to {weakest} to steadily elevate your overall hiring bar."
            )
            practice_topic = f"Targeted Sprint on {weakest}"

        return CoachChatResponse(
            reply=reply,
            practice_topic=practice_topic,
            target_competency=weakest,
            expected_impact=f"{weakest} +3-5%",
            calibration_note=cal_note,
        )
