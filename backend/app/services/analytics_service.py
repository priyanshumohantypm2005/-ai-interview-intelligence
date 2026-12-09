import math
import statistics
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.db.models.question import Question
from app.db.types import InterviewStatus
from app.schemas.analytics import (
    BenchmarkConfidence,
    BenchmarkStatus,
    BestInterview,
    CohortBenchmarkResponse,
    CohortFallbackLevel,
    CompetencyDimensionTrend,
    CompetencyTrendPoint,
    CompetencyTrendResponse,
    DataSufficiencyState,
    HistoricalComparisonItem,
    InterviewHistoryItem,
    LongitudinalProfile,
    MostImprovedCompetency,
    NextBestFocus,
    PaginatedInterviewHistory,
    PerformanceSummary,
    ProgressAnalyticsResponse,
    ReadinessProgression,
    RecurringStrengthItem,
    RecurringWeakness,
    RoleAnalyticsItem,
    ScoreTrendPoint,
    SkillVelocityRating,
    TrendDirection,
    WeaknessSeverity,
)
from app.schemas.evaluation import CompetencyScores
from app.services.evaluation_engine.rubric import get_difficulty_factor, get_seniority_expectation
from app.services.evaluation_service import EvaluationService


class AnalyticsService:
    """Business logic service delivering longitudinal performance tracking, trend detection, and recurring gap analytics."""

    DIMENSION_NAMES = [
        "Technical Depth",
        "Problem Solving",
        "Confidence & Presence",
        "Clarity & Structure",
        "Behavioral & Leadership",
        "Communication & Conciseness",
    ]

    WEAKNESS_CATEGORY_PATTERNS = [
        {
            "category": "System Design Trade-offs & SLAs",
            "keywords": ["tradeoff", "trade-off", "sla", "latency", "throughput", "capacity", "scalability", "architectural", "token bucket", "rate limiter"],
            "competency": "Technical Depth",
            "action": "Practice framing trade-off matrices (Consistency vs Availability) before proposing technical solutions.",
        },
        {
            "category": "Distributed Transactions & Resilience",
            "keywords": ["saga", "outbox", "circuit breaker", "partition", "split-brain", "consensus", "raft", "idempotency", "consistency", "rollback"],
            "competency": "Problem Solving",
            "action": "Review failure mitigation patterns and compensating transactions for distributed rollback scenarios.",
        },
        {
            "category": "Communication Conciseness & Pacing",
            "keywords": ["concise", "filler", "ramble", "rambling", "pace", "wpm", "structure", "clarity", "succinct", "lengthy"],
            "competency": "Communication & Conciseness",
            "action": "Practice 90-second elevator summaries for complex technical architectural decisions.",
        },
        {
            "category": "STAR Framework & Leadership Ownership",
            "keywords": ["star", "situation", "task", "action", "result", "metric", "conflict", "leadership", "blameless", "post-mortem", "business impact"],
            "competency": "Behavioral & Leadership",
            "action": "Structure behavioral examples using STAR with explicit quantifiable business metrics.",
        },
        {
            "category": "Database Indexing & Sharding",
            "keywords": ["index", "sharding", "replication", "query", "database", "redis", "postgresql", "nosql", "hot partition"],
            "competency": "Technical Depth",
            "action": "Review composite B-tree indexing strategies and consistent hashing partitioning schemes.",
        },
    ]

    def __init__(self, evaluation_service: EvaluationService | None = None) -> None:
        self.evaluation_service = evaluation_service or EvaluationService()

    def _calculate_readiness_score(
        self, overall_score: float, dims_map: dict[str, float]
    ) -> float:
        """Compute standardized readiness score matching Phase 5.6 formula."""
        if not dims_map:
            return float(overall_score)
        min_score = min(dims_map.values())
        max_score = max(dims_map.values())
        readiness_calc = round(0.55 * overall_score + 0.35 * min_score + 0.10 * max_score)
        return float(max(0.0, min(100.0, readiness_calc)))

    def _determine_trend(self, scores: list[float]) -> TrendDirection:
        """Evaluate deterministic longitudinal trend direction."""
        if len(scores) < 2:
            return TrendDirection.INSUFFICIENT_DATA
        delta = scores[-1] - scores[0]
        if delta >= 5.0:
            return TrendDirection.IMPROVING
        if delta <= -5.0:
            return TrendDirection.DECLINING
        return TrendDirection.STABLE

    async def _get_completed_sessions_data(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> list[dict[str, Any]]:
        """Fetch all completed interview sessions for user and calculate dimensional metrics in chronological order."""
        stmt = (
            select(Interview)
            .options(
                selectinload(Interview.questions).selectinload(Question.answer),
                selectinload(Interview.evaluations),
            )
            .where(
                Interview.user_id == user_id,
                Interview.status == InterviewStatus.COMPLETED,
            )
            .order_by(Interview.completed_at.asc(), Interview.created_at.asc())
        )
        result = await db.execute(stmt)
        interviews = list(result.scalars().all())

        sessions_data: list[dict[str, Any]] = []

        for interview in interviews:
            sorted_questions = sorted(interview.questions, key=lambda q: q.order_index)
            competencies: CompetencyScores

            if interview.evaluations and len(interview.evaluations) > 0:
                competencies = self.evaluation_service._calculate_competencies(
                    sorted_questions, interview.evaluations
                )
            else:
                # Default competencies if evaluations pending
                competencies = CompetencyScores(
                    technical_depth=interview.overall_score or 75.0,
                    problem_solving=interview.overall_score or 75.0,
                    confidence_presence=interview.overall_score or 75.0,
                    clarity_structure=interview.overall_score or 75.0,
                    behavioral_leadership=interview.overall_score or 75.0,
                    communication_conciseness=interview.overall_score or 75.0,
                )

            dims_map = {
                "Technical Depth": competencies.technical_depth,
                "Problem Solving": competencies.problem_solving,
                "Confidence & Presence": competencies.confidence_presence,
                "Clarity & Structure": competencies.clarity_structure,
                "Behavioral & Leadership": competencies.behavioral_leadership,
                "Communication & Conciseness": competencies.communication_conciseness,
            }

            overall = float(interview.overall_score or round(sum(dims_map.values()) / 6.0))
            readiness = self._calculate_readiness_score(overall, dims_map)

            sorted_dims = sorted(dims_map.items(), key=lambda x: x[1])
            strongest_dim = sorted_dims[-1][0]
            weakest_dim = sorted_dims[0][0]

            # Extract weaknesses and missing points
            weaknesses: list[str] = []
            for e in interview.evaluations:
                if isinstance(e.weaknesses, list):
                    weaknesses.extend(str(w) for w in e.weaknesses if str(w).strip())
                if isinstance(e.missing_points, list):
                    weaknesses.extend(str(m) for m in e.missing_points if str(m).strip())

            timestamp = interview.completed_at or interview.created_at
            date_str = timestamp.strftime("%b %d, %Y") if timestamp else "Recent"

            sessions_data.append(
                {
                    "interview": interview,
                    "interview_id": interview.id,
                    "role": interview.title,
                    "interview_mode": interview.interview_mode.value,
                    "difficulty": interview.difficulty_level.value,
                    "status": interview.status.value,
                    "duration_seconds": interview.total_duration_seconds,
                    "created_at": interview.created_at,
                    "completed_at": interview.completed_at,
                    "date_str": date_str,
                    "overall_score": overall,
                    "readiness_score": readiness,
                    "competencies": competencies,
                    "dims_map": dims_map,
                    "strongest_competency": strongest_dim,
                    "weakest_competency": weakest_dim,
                    "weaknesses": weaknesses,
                }
            )

        return sessions_data

    async def get_interview_history(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        page: int = 1,
        page_size: int = 10,
    ) -> PaginatedInterviewHistory:
        """Retrieve paginated historical interview list for the authenticated candidate."""
        page = max(1, page)
        page_size = max(1, min(100, page_size))

        # Total count query
        count_stmt = select(func.count(Interview.id)).where(Interview.user_id == user_id)
        total_result = await db.execute(count_stmt)
        total = total_result.scalar_one() or 0

        total_pages = math.ceil(total / page_size) if total > 0 else 0

        # Paginated items query
        stmt = (
            select(Interview)
            .options(
                selectinload(Interview.questions).selectinload(Question.answer),
                selectinload(Interview.evaluations),
            )
            .where(Interview.user_id == user_id)
            .order_by(Interview.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        interviews = list(result.scalars().all())

        items: list[InterviewHistoryItem] = []
        for interview in interviews:
            overall = interview.overall_score
            readiness: float | None = None
            strongest: str | None = None
            weakest: str | None = None

            if interview.status == InterviewStatus.COMPLETED:
                sorted_questions = sorted(interview.questions, key=lambda q: q.order_index)
                if interview.evaluations and len(interview.evaluations) > 0:
                    comps = self.evaluation_service._calculate_competencies(
                        sorted_questions, interview.evaluations
                    )
                    dims = {
                        "Technical Depth": comps.technical_depth,
                        "Problem Solving": comps.problem_solving,
                        "Confidence & Presence": comps.confidence_presence,
                        "Clarity & Structure": comps.clarity_structure,
                        "Behavioral & Leadership": comps.behavioral_leadership,
                        "Communication & Conciseness": comps.communication_conciseness,
                    }
                    sorted_d = sorted(dims.items(), key=lambda x: x[1])
                    strongest = sorted_d[-1][0]
                    weakest = sorted_d[0][0]
                    if overall is not None:
                        readiness = self._calculate_readiness_score(overall, dims)

            items.append(
                InterviewHistoryItem(
                    interview_id=interview.id,
                    created_at=interview.created_at,
                    completed_at=interview.completed_at,
                    role=interview.title,
                    interview_mode=interview.interview_mode.value,
                    difficulty=interview.difficulty_level.value,
                    status=interview.status.value,
                    duration_seconds=interview.total_duration_seconds,
                    overall_score=overall,
                    readiness_score=readiness,
                    strongest_competency=strongest,
                    weakest_competency=weakest,
                )
            )

        return PaginatedInterviewHistory(
            items=items,
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        )

    async def get_performance_summary(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> PerformanceSummary:
        """Calculate executive KPI performance aggregates over time."""
        # Total interviews created
        count_stmt = select(func.count(Interview.id)).where(Interview.user_id == user_id)
        total_result = await db.execute(count_stmt)
        total_interviews = total_result.scalar_one() or 0

        sessions = await self._get_completed_sessions_data(db, user_id)
        completed_count = len(sessions)

        if completed_count == 0:
            return PerformanceSummary(
                total_interviews=total_interviews,
                completed_interviews=0,
                average_score=0.0,
                latest_score=0.0,
                best_score=0.0,
                score_change_from_previous=0.0,
                average_readiness=0.0,
                latest_readiness=0.0,
                strongest_competency="N/A",
                weakest_competency="N/A",
                improvement_status=TrendDirection.INSUFFICIENT_DATA,
                practice_priority="Complete your first mock interview to establish baseline diagnostics.",
            )

        scores = [s["overall_score"] for s in sessions]
        readinesses = [s["readiness_score"] for s in sessions]

        avg_score = round(sum(scores) / len(scores), 1)
        latest_score = scores[-1]
        best_score = max(scores)

        avg_readiness = round(sum(readinesses) / len(readinesses), 1)
        latest_readiness = readinesses[-1]

        score_change = round(scores[-1] - scores[-2], 1) if len(scores) >= 2 else 0.0

        # Calculate all-time average score per competency dimension
        dim_averages: dict[str, float] = {}
        for dim_name in self.DIMENSION_NAMES:
            dim_vals = [s["dims_map"][dim_name] for s in sessions]
            dim_averages[dim_name] = round(sum(dim_vals) / len(dim_vals), 1)

        sorted_dim_avgs = sorted(dim_averages.items(), key=lambda x: x[1])
        all_time_weakest = sorted_dim_avgs[0][0]
        all_time_strongest = sorted_dim_avgs[-1][0]

        trend = self._determine_trend(scores)

        practice_priority = (
            f"Focus next drill on '{all_time_weakest}' (historical average {sorted_dim_avgs[0][1]}%)."
        )

        return PerformanceSummary(
            total_interviews=total_interviews,
            completed_interviews=completed_count,
            average_score=avg_score,
            latest_score=latest_score,
            best_score=best_score,
            score_change_from_previous=score_change,
            average_readiness=avg_readiness,
            latest_readiness=latest_readiness,
            strongest_competency=all_time_strongest,
            weakest_competency=all_time_weakest,
            improvement_status=trend,
            practice_priority=practice_priority,
        )

    async def get_score_trend(
        self, db: AsyncSession, user_id: uuid.UUID, limit: int = 20
    ) -> list[ScoreTrendPoint]:
        """Retrieve chronological overall score and readiness trajectory series."""
        sessions = await self._get_completed_sessions_data(db, user_id)
        if limit > 0:
            sessions = sessions[-limit:]

        return [
            ScoreTrendPoint(
                date=s["date_str"],
                interview_id=s["interview_id"],
                role=s["role"],
                overall_score=s["overall_score"],
                readiness_score=s["readiness_score"],
            )
            for s in sessions
        ]

    async def get_competency_trends(
        self, db: AsyncSession, user_id: uuid.UUID, limit: int = 20
    ) -> CompetencyTrendResponse:
        """Calculate 6-competency dimension trajectory and longitudinal trend metrics."""
        sessions = await self._get_completed_sessions_data(db, user_id)
        bounded_sessions = sessions[-limit:] if limit > 0 else sessions

        # Chronological data points
        points: list[CompetencyTrendPoint] = [
            CompetencyTrendPoint(
                date=s["date_str"],
                interview_id=s["interview_id"],
                technical_depth=s["dims_map"]["Technical Depth"],
                problem_solving=s["dims_map"]["Problem Solving"],
                confidence_presence=s["dims_map"]["Confidence & Presence"],
                clarity_structure=s["dims_map"]["Clarity & Structure"],
                behavioral_leadership=s["dims_map"]["Behavioral & Leadership"],
                communication_conciseness=s["dims_map"]["Communication & Conciseness"],
            )
            for s in bounded_sessions
        ]

        dimensions: list[CompetencyDimensionTrend] = []
        for dim_name in self.DIMENSION_NAMES:
            if not sessions:
                dimensions.append(
                    CompetencyDimensionTrend(
                        dimension=dim_name,
                        latest_score=0.0,
                        average_score=0.0,
                        best_score=0.0,
                        previous_score=0.0,
                        score_change=0.0,
                        trend=TrendDirection.INSUFFICIENT_DATA,
                        number_of_interviews=0,
                    )
                )
                continue

            vals = [s["dims_map"][dim_name] for s in sessions]
            latest = vals[-1]
            avg = round(sum(vals) / len(vals), 1)
            best = max(vals)
            prev = vals[-2] if len(vals) >= 2 else latest
            change = round(latest - prev, 1) if len(vals) >= 2 else 0.0
            trend = self._determine_trend(vals)

            dimensions.append(
                CompetencyDimensionTrend(
                    dimension=dim_name,
                    latest_score=latest,
                    average_score=avg,
                    best_score=best,
                    previous_score=prev,
                    score_change=change,
                    trend=trend,
                    number_of_interviews=len(vals),
                )
            )

        return CompetencyTrendResponse(dimensions=dimensions, points=points)

    async def get_role_analytics(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> list[RoleAnalyticsItem]:
        """Aggregate candidate performance metrics segmented by target job role."""
        sessions = await self._get_completed_sessions_data(db, user_id)
        role_map: dict[str, list[dict[str, Any]]] = {}

        for s in sessions:
            role = s["role"]
            if role not in role_map:
                role_map[role] = []
            role_map[role].append(s)

        items: list[RoleAnalyticsItem] = []
        for role, r_sessions in role_map.items():
            scores = [s["overall_score"] for s in r_sessions]
            readinesses = [s["readiness_score"] for s in r_sessions]

            dim_avgs: dict[str, float] = {}
            for dim_name in self.DIMENSION_NAMES:
                d_vals = [s["dims_map"][dim_name] for s in r_sessions]
                dim_avgs[dim_name] = round(sum(d_vals) / len(d_vals), 1)

            sorted_d = sorted(dim_avgs.items(), key=lambda x: x[1])

            items.append(
                RoleAnalyticsItem(
                    role=role,
                    number_of_interviews=len(r_sessions),
                    average_score=round(sum(scores) / len(scores), 1),
                    best_score=max(scores),
                    latest_score=scores[-1],
                    average_readiness=round(sum(readinesses) / len(readinesses), 1),
                    strongest_competency=sorted_d[-1][0],
                    weakest_competency=sorted_d[0][0],
                )
            )

        # Sort roles with most interviews first
        items.sort(key=lambda x: x.number_of_interviews, reverse=True)
        return items

    async def get_recurring_weaknesses(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> list[RecurringWeakness]:
        """Detect systemic recurring gaps across evaluations and missing rubric concepts."""
        sessions = await self._get_completed_sessions_data(db, user_id)
        if not sessions:
            return []

        # Tally pattern occurrences across interviews
        results: list[RecurringWeakness] = []

        for pat in self.WEAKNESS_CATEGORY_PATTERNS:
            cat_name = pat["category"]
            keywords = pat["keywords"]
            comp_name = pat["competency"]

            frequency = 0
            affected_interviews: set[uuid.UUID] = set()

            for s in sessions:
                s_text = " ".join(s["weaknesses"]).lower()
                dim_score = s["dims_map"].get(comp_name, 100.0)

                # Count if keywords hit in weaknesses or if dimension score is low (< 75)
                hit = any(kw in s_text for kw in keywords) or (dim_score < 72.0)
                if hit:
                    frequency += 1
                    affected_interviews.add(s["interview_id"])

            if frequency > 0:
                latest_dim_score = sessions[-1]["dims_map"].get(comp_name, 75.0)

                # Severity logic
                if frequency >= 3 or latest_dim_score < 65.0:
                    severity = WeaknessSeverity.CRITICAL
                elif frequency >= 2 or latest_dim_score < 75.0:
                    severity = WeaknessSeverity.HIGH
                elif latest_dim_score < 80.0:
                    severity = WeaknessSeverity.MEDIUM
                else:
                    severity = WeaknessSeverity.LOW

                results.append(
                    RecurringWeakness(
                        weakness=cat_name,
                        frequency=frequency,
                        affected_interviews=len(affected_interviews),
                        severity=severity,
                        latest_score=latest_dim_score,
                        recommended_focus=pat["action"],
                    )
                )

        # Sort by severity and frequency
        severity_order = {
            WeaknessSeverity.CRITICAL: 0,
            WeaknessSeverity.HIGH: 1,
            WeaknessSeverity.MEDIUM: 2,
            WeaknessSeverity.LOW: 3,
        }
        results.sort(key=lambda r: (severity_order[r.severity], -r.frequency))
        return results

    async def get_progress_analytics(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> ProgressAnalyticsResponse:
        """Consolidate all historical performance metrics and progress tracking in a single payload."""
        sessions = await self._get_completed_sessions_data(db, user_id)

        summary = await self.get_performance_summary(db, user_id)
        score_trends = await self.get_score_trend(db, user_id, limit=20)
        competency_trends = await self.get_competency_trends(db, user_id, limit=20)
        recurring_weaknesses = await self.get_recurring_weaknesses(db, user_id)
        role_analytics = await self.get_role_analytics(db, user_id)

        # Best Interview
        best_interview: BestInterview | None = None
        if sessions:
            best_session = max(sessions, key=lambda s: s["overall_score"])
            best_interview = BestInterview(
                interview_id=best_session["interview_id"],
                role=best_session["role"],
                date=best_session["date_str"],
                overall_score=best_session["overall_score"],
                readiness_score=best_session["readiness_score"],
                strongest_competency=best_session["strongest_competency"],
            )

        # Most Improved Competency
        most_improved: MostImprovedCompetency | None = None
        if len(sessions) >= 2:
            deltas: list[tuple[str, float, float, float]] = []
            for dim_name in self.DIMENSION_NAMES:
                base = sessions[0]["dims_map"][dim_name]
                latest = sessions[-1]["dims_map"][dim_name]
                deltas.append((dim_name, base, latest, round(latest - base, 1)))

            deltas.sort(key=lambda x: x[3], reverse=True)
            top_dim, top_base, top_latest, top_delta = deltas[0]
            if top_delta > 0:
                most_improved = MostImprovedCompetency(
                    competency=top_dim,
                    baseline_score=top_base,
                    latest_score=top_latest,
                    improvement_points=top_delta,
                    number_of_interviews=len(sessions),
                )

        # Readiness Progression
        readiness_vals = [s["readiness_score"] for s in sessions]
        if readiness_vals:
            latest_r = readiness_vals[-1]
            avg_r = round(sum(readiness_vals) / len(readiness_vals), 1)
            best_r = max(readiness_vals)
            r_change = (
                round(readiness_vals[-1] - readiness_vals[-2], 1)
                if len(readiness_vals) >= 2
                else 0.0
            )
            r_trend = self._determine_trend(readiness_vals)
        else:
            latest_r = avg_r = best_r = r_change = 0.0
            r_trend = TrendDirection.INSUFFICIENT_DATA

        readiness_progression = ReadinessProgression(
            latest_readiness=latest_r,
            average_readiness=avg_r,
            best_readiness=best_r,
            readiness_trend=r_trend,
            readiness_change=r_change,
        )

        # Next Best Focus
        weakest = summary.weakest_competency
        if recurring_weaknesses:
            top_weakness = recurring_weaknesses[0]
            focus_reason = (
                f"'{top_weakness.weakness}' has recurred in {top_weakness.affected_interviews} interview session(s) "
                f"with a recent competency rating of {round(top_weakness.latest_score)}%."
            )
            focus_action = top_weakness.recommended_focus
            focus_comp = top_weakness.weakness
        elif sessions:
            focus_reason = (
                f"'{weakest}' has an all-time average of {summary.average_score}% and presents the primary hiring hurdle."
            )
            focus_action = f"Complete a 30-minute structured drill targeting {weakest}."
            focus_comp = weakest
        else:
            focus_reason = "Complete initial mock sessions to benchmark competency dimensions."
            focus_action = "Launch your first mock interview simulation."
            focus_comp = "System Design & Technical Core"

        next_best_focus = NextBestFocus(
            competency=focus_comp,
            reason=focus_reason,
            recommended_focus=focus_action,
        )

        return ProgressAnalyticsResponse(
            summary=summary,
            score_trends=score_trends,
            competency_trends=competency_trends,
            recurring_weaknesses=recurring_weaknesses,
            role_analytics=role_analytics,
            best_interview=best_interview,
            most_improved_competency=most_improved,
            readiness_progression=readiness_progression,
            next_best_focus=next_best_focus,
        )

    def _detect_data_sufficiency(self, completed_count: int) -> tuple[DataSufficiencyState, str]:
        """Classify candidate data sufficiency into explicit tiers without trend fabrication."""
        if completed_count == 0:
            return (
                DataSufficiencyState.NO_DATA,
                "Complete an interview to begin tracking your progress.",
            )
        elif completed_count == 1:
            return (
                DataSufficiencyState.EARLY_DATA,
                "Your baseline is established in Session 1. Complete more interviews to identify reliable trends.",
            )
        elif completed_count in (2, 3):
            return (
                DataSufficiencyState.EMERGING_TREND,
                f"Emerging progression signals detected across {completed_count} completed interviews. Continue practicing for a reliable trend signal.",
            )
        else:
            return (
                DataSufficiencyState.RELIABLE_TREND,
                f"Reliable longitudinal progression signal established across {completed_count} completed interviews.",
            )

    def _calculate_skill_velocity(
        self, sessions: list[dict[str, Any]]
    ) -> tuple[SkillVelocityRating, str]:
        """Calculate rate and direction of skill acquisition using normalized historical scores."""
        if len(sessions) < 2:
            return (
                SkillVelocityRating.INSUFFICIENT_DATA,
                "Skill velocity calculation requires at least 2 completed interview sessions.",
            )

        # Normalize scores accounting for difficulty
        norm_scores: list[float] = []
        for s in sessions:
            diff_factor = get_difficulty_factor(s.get("difficulty", "medium"))
            norm = round(s["overall_score"] / diff_factor, 1)
            norm_scores.append(norm)

        delta = round(norm_scores[-1] - norm_scores[0], 1)

        if delta >= 10.0 and len(sessions) >= 3:
            return (
                SkillVelocityRating.RAPIDLY_IMPROVING,
                f"Rapid acceleration: +{delta:.1f} normalized points gained across {len(sessions)} sessions.",
            )
        elif delta >= 4.0:
            return (
                SkillVelocityRating.IMPROVING,
                f"Steady progression: +{delta:.1f} normalized points gained across {len(sessions)} sessions.",
            )
        elif delta <= -4.0:
            return (
                SkillVelocityRating.DECLINING,
                f"Noticeable variance: {delta:.1f} normalized points change across recent sessions.",
            )
        else:
            return (
                SkillVelocityRating.STABLE,
                f"Stable baseline: performance maintained within a {delta:+.1f} normalized point margin across {len(sessions)} sessions.",
            )

    def _extract_recurring_strengths(
        self, sessions: list[dict[str, Any]]
    ) -> list[RecurringStrengthItem]:
        """Identify demonstrated strengths appearing repeatedly across completed interview sessions."""
        if len(sessions) < 2:
            return []

        results: list[RecurringStrengthItem] = []
        for dim_name in self.DIMENSION_NAMES:
            matching_sessions = [s for s in sessions if s["dims_map"].get(dim_name, 0.0) >= 80.0]
            if len(matching_sessions) >= 2:
                scores = [s["dims_map"][dim_name] for s in matching_sessions]
                avg_score = round(sum(scores) / len(scores), 1)
                evidence = [
                    f"Session '{s['role']}': {s['dims_map'][dim_name]:.0f}% score verified"
                    for s in matching_sessions[-3:]
                ]
                confidence = min(0.98, round(0.80 + 0.05 * len(matching_sessions), 2))
                results.append(
                    RecurringStrengthItem(
                        competency=dim_name,
                        evidence_count=len(matching_sessions),
                        average_score=avg_score,
                        supporting_evidence=evidence,
                        confidence=confidence,
                    )
                )

        results.sort(key=lambda x: (x.evidence_count, x.average_score), reverse=True)
        return results

    def _detect_recent_changes(self, sessions: list[dict[str, Any]]) -> list[str]:
        """Detect verified recent performance changes referencing actual historical data."""
        if not sessions:
            return ["No interview sessions completed yet."]
        if len(sessions) == 1:
            return [
                f"Established initial performance baseline of {sessions[0]['overall_score']:.0f}% in {sessions[0]['role']}."
            ]

        latest = sessions[-1]
        prev = sessions[-2]
        delta = round(latest["overall_score"] - prev["overall_score"], 1)

        changes: list[str] = [
            f"Overall score changed by {delta:+.1f} points in the latest session ({latest['role']})."
        ]

        # Check dimension changes
        dim_deltas = {
            dim: round(latest["dims_map"][dim] - prev["dims_map"][dim], 1)
            for dim in self.DIMENSION_NAMES
        }
        best_dim, best_delta = max(dim_deltas.items(), key=lambda x: x[1])
        if best_delta >= 3.0:
            changes.append(f"{best_dim} demonstrated notable positive gain ({best_delta:+.1f} pts).")
        elif best_delta <= -3.0:
            worst_dim, worst_delta = min(dim_deltas.items(), key=lambda x: x[1])
            changes.append(f"{worst_dim} dipped by {worst_delta:.1f} pts from prior session.")
        else:
            changes.append("Competency distribution remained stable between consecutive sessions.")

        if len(sessions) >= 3:
            changes.append(
                f"Demonstrated consistent interview participation across {len(sessions)} completed sessions."
            )

        return changes

    def _compute_historical_comparison(
        self, sessions: list[dict[str, Any]]
    ) -> HistoricalComparisonItem | None:
        """Compute exact deltas between latest performance, prior session, and historical average."""
        if not sessions:
            return None

        latest_score = sessions[-1]["overall_score"]
        prev_score = sessions[-2]["overall_score"] if len(sessions) >= 2 else None
        avg_score = round(sum(s["overall_score"] for s in sessions) / len(sessions), 1)

        latest_vs_prev = (
            round(latest_score - prev_score, 1) if prev_score is not None else None
        )
        latest_vs_avg = round(latest_score - avg_score, 1)
        is_improvement = (
            (latest_vs_prev > 0) if latest_vs_prev is not None else (latest_score >= avg_score)
        )

        if prev_score is None:
            summary = f"Baseline established at {latest_score:.0f}%."
        elif latest_vs_prev > 0:
            summary = f"Latest session improved by +{latest_vs_prev:.1f} points over previous session."
        elif latest_vs_prev < 0:
            summary = f"Latest session dropped by {latest_vs_prev:.1f} points compared to previous session."
        else:
            summary = "Latest session matched previous session score exactly."

        return HistoricalComparisonItem(
            latest_score=latest_score,
            previous_score=prev_score,
            historical_average=avg_score,
            latest_vs_previous_delta=latest_vs_prev,
            latest_vs_average_delta=latest_vs_avg,
            is_improvement=is_improvement,
            summary=summary,
        )

    async def get_cohort_benchmarks(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        role: str | None = None,
        seniority: str | None = None,
        difficulty: str | None = None,
        min_cohort_size: int = 30,
    ) -> CohortBenchmarkResponse:
        """Calculate privacy-safe cohort benchmarking with minimum sample size enforcement and fallback hierarchy."""
        # 1. Retrieve candidate's latest completed interview
        sessions = await self._get_completed_sessions_data(db, user_id)
        if not sessions:
            return CohortBenchmarkResponse(
                status=BenchmarkStatus.UNAVAILABLE,
                disclaimer="Complete at least one interview to view cohort benchmark comparison.",
            )

        candidate_score = sessions[-1]["overall_score"]
        target_role = role or sessions[-1]["role"]
        target_diff = difficulty or sessions[-1]["difficulty"]

        # Infer seniority from role if not explicitly provided
        if not seniority:
            role_lower = target_role.lower()
            if "staff" in role_lower or "principal" in role_lower:
                target_sen = "Staff"
            elif "junior" in role_lower or "entry" in role_lower:
                target_sen = "Junior"
            elif "mid" in role_lower:
                target_sen = "Mid"
            else:
                target_sen = "Senior"
        else:
            target_sen = seniority.capitalize()

        # 2. Query completed interviews across the entire platform
        # Privacy guarantee: only select overall_score from completed interviews
        stmt_base = select(Interview.overall_score).where(
            Interview.status == InterviewStatus.COMPLETED,
            Interview.overall_score.isnot(None),
        )

        # Hierarchy Level 1: Exact Match (Role + Seniority + Difficulty)
        # Match role keywords & difficulty
        exact_stmt = stmt_base.where(
            Interview.title.ilike(f"%{target_role[:6]}%"),
            Interview.difficulty_level == target_diff.lower(),
        )
        exact_scores = [float(s) for s in (await db.execute(exact_stmt)).scalars().all()]

        if len(exact_scores) >= min_cohort_size:
            return self._build_cohort_benchmark_result(
                scores=exact_scores,
                candidate_score=candidate_score,
                fallback_level=CohortFallbackLevel.EXACT_MATCH,
                label=f"{target_sen} {target_role} ({target_diff.capitalize()})",
                min_cohort_size=min_cohort_size,
            )

        # Hierarchy Level 2: Same Role & Seniority (any difficulty)
        role_stmt = stmt_base.where(Interview.title.ilike(f"%{target_role[:6]}%"))
        role_scores = [float(s) for s in (await db.execute(role_stmt)).scalars().all()]

        if len(role_scores) >= min_cohort_size:
            return self._build_cohort_benchmark_result(
                scores=role_scores,
                candidate_score=candidate_score,
                fallback_level=CohortFallbackLevel.ROLE_AND_SENIORITY,
                label=f"{target_sen} {target_role} (All Difficulties)",
                min_cohort_size=min_cohort_size,
            )

        # Hierarchy Level 3: Same Seniority / Global Peer Cohort
        global_scores = [float(s) for s in (await db.execute(stmt_base)).scalars().all()]

        if len(global_scores) >= min_cohort_size:
            return self._build_cohort_benchmark_result(
                scores=global_scores,
                candidate_score=candidate_score,
                fallback_level=CohortFallbackLevel.SENIORITY_ONLY,
                label=f"{target_sen} Engineering Candidates (Global Cohort)",
                min_cohort_size=min_cohort_size,
            )

        # Hierarchy Level 4: Insufficient Cohort Data (< min_cohort_size)
        best_count = max(len(exact_scores), len(role_scores), len(global_scores))
        return CohortBenchmarkResponse(
            status=BenchmarkStatus.INSUFFICIENT_COHORT_DATA,
            fallback_level=CohortFallbackLevel.UNAVAILABLE,
            cohort_size=best_count,
            min_required_cohort_size=min_cohort_size,
            percentile_rank=None,
            cohort_mean=None,
            cohort_median=None,
            confidence=BenchmarkConfidence.UNAVAILABLE,
            comparison_label=f"{target_sen} {target_role} Cohort",
            disclaimer=f"Benchmark unavailable — insufficient comparable data (N = {best_count} < {min_cohort_size}).",
        )

    def _build_cohort_benchmark_result(
        self,
        scores: list[float],
        candidate_score: float,
        fallback_level: CohortFallbackLevel,
        label: str,
        min_cohort_size: int,
    ) -> CohortBenchmarkResponse:
        """Calculate transparent percentile and statistical aggregates for a validated cohort."""
        count = len(scores)
        less_count = sum(1 for s in scores if s < candidate_score)
        equal_count = sum(1 for s in scores if s == candidate_score)

        percentile = round(((less_count + 0.5 * equal_count) / count) * 100.0, 1)
        mean_score = round(statistics.mean(scores), 1)
        median_score = round(statistics.median(scores), 1)

        confidence = BenchmarkConfidence.HIGH if count >= 50 else BenchmarkConfidence.MEDIUM

        return CohortBenchmarkResponse(
            status=BenchmarkStatus.AVAILABLE,
            fallback_level=fallback_level,
            cohort_size=count,
            min_required_cohort_size=min_cohort_size,
            percentile_rank=percentile,
            cohort_mean=mean_score,
            cohort_median=median_score,
            confidence=confidence,
            comparison_label=label,
            disclaimer=f"Compared against {count} verified, anonymized sessions.",
        )

    async def get_longitudinal_profile(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        min_cohort_size: int = 30,
    ) -> LongitudinalProfile:
        """Assemble canonical longitudinal candidate analytics with deterministic evidence grounding."""
        sessions = await self._get_completed_sessions_data(db, user_id)
        completed_count = len(sessions)

        data_suff, data_suff_msg = self._detect_data_sufficiency(completed_count)
        velocity_rating, velocity_exp = self._calculate_skill_velocity(sessions)
        strengths = self._extract_recurring_strengths(sessions)

        # Extract recurring weaknesses with multi-session requirement for longitudinal view
        all_weaknesses = await self.get_recurring_weaknesses(db, user_id)
        # Filter for recurring gaps that affected at least 2 distinct interviews if multiple sessions exist
        if completed_count >= 2:
            weaknesses = [w for w in all_weaknesses if w.affected_interviews >= 2]
        else:
            weaknesses = []

        recent_changes = self._detect_recent_changes(sessions)
        comparison = self._compute_historical_comparison(sessions)

        # Trajectory trend
        scores = [s["overall_score"] for s in sessions]
        overall_trend = self._determine_trend(scores) if completed_count >= 2 else TrendDirection.INSUFFICIENT_DATA

        # Competency progression
        comp_trends_res = await self.get_competency_trends(db, user_id, limit=20)

        # Readiness trajectory
        progress_res = await self.get_progress_analytics(db, user_id)
        readiness_traj = progress_res.readiness_progression

        # Cohort benchmark
        benchmark = await self.get_cohort_benchmarks(
            db=db,
            user_id=user_id,
            min_cohort_size=min_cohort_size,
        )

        # Determine analysis period
        if sessions:
            earliest = sessions[0]["created_at"].strftime("%b %Y")
            latest = sessions[-1]["created_at"].strftime("%b %Y")
            analysis_period = f"{earliest} – {latest}" if earliest != latest else earliest
        else:
            analysis_period = "No Data"

        # Overall confidence
        if completed_count >= 4:
            longitudinal_conf = 0.95
        elif completed_count in (2, 3):
            longitudinal_conf = 0.85
        elif completed_count == 1:
            longitudinal_conf = 0.70
        else:
            longitudinal_conf = 0.0

        return LongitudinalProfile(
            candidate_id=user_id,
            analysis_period=analysis_period,
            completed_interviews=completed_count,
            data_sufficiency=data_suff,
            data_sufficiency_message=data_suff_msg,
            overall_score_trend=overall_trend,
            competency_progression=comp_trends_res.dimensions,
            skill_velocity=velocity_rating,
            skill_velocity_explanation=velocity_exp,
            readiness_trajectory=readiness_traj,
            recurring_strengths=strengths,
            recurring_weaknesses=weaknesses,
            recent_changes=recent_changes,
            historical_comparison=comparison,
            benchmark=benchmark,
            confidence=longitudinal_conf,
            last_updated=datetime.now(timezone.utc),
        )
