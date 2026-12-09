"""Service orchestrator for coding interview problems, execution, submissions, and evaluation."""

from __future__ import annotations

import asyncio
import time
from typing import Any
import uuid

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models.coding_submission import CodingSubmission
from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.db.models.question import Question
from app.db.types import CodingSubmissionStatus, DifficultyLevel, InterviewMode, InterviewStatus
from app.services.coding.evaluator import CodingEvaluationEngine
from app.services.coding.models import (
    CodeExecutionResult,
    CodingDifficulty,
    CodingEvaluationResult,
    CodingProblem,
    ExecutionStatus,
    TestCase,
)
from app.services.coding.problem_bank import CODING_PROBLEMS, get_all_problems, get_problem_by_id
from app.services.coding.sandbox import SecureExecutionEngine


class CodingService:
    """Orchestrates coding problem retrieval, safe execution, and submission persistence."""

    def __init__(self):
        self.sandbox = SecureExecutionEngine()
        self.evaluator = CodingEvaluationEngine()
        # In-memory idempotency cache: (user_id, problem_id, key) -> timestamp
        self._idempotency_cache: dict[str, float] = {}

    def list_problems(
        self,
        difficulty: str | None = None,
        category: str | None = None,
        query: str | None = None,
    ) -> list[dict[str, Any]]:
        """Returns public problem summaries (strictly strips hidden tests and reference solutions)."""
        problems = get_all_problems()
        result = []

        diff_filter = difficulty.lower() if difficulty else None
        cat_filter = category.lower() if category else None
        q_filter = query.lower() if query else None

        for p in problems:
            if diff_filter and p.difficulty.value != diff_filter:
                continue
            if cat_filter and p.category.value != cat_filter:
                continue
            if q_filter and (q_filter not in p.title.lower() and q_filter not in p.description.lower()):
                continue

            result.append(
                {
                    "problem_id": p.problem_id,
                    "title": p.title,
                    "difficulty": p.difficulty.value,
                    "category": p.category.value,
                    "competencies": p.competencies,
                    "constraints": p.constraints,
                    "expected_complexity": p.expected_complexity,
                    "citations": p.citations,
                }
            )

        return result

    def get_problem(self, problem_id: str) -> dict[str, Any] | None:
        """Retrieves single problem details with visible test cases only (conceals hidden tests and solutions)."""
        problem = get_problem_by_id(problem_id)
        if not problem:
            return None

        # Mask visible test cases so hidden tests are never exposed
        visible_tests = [
            {
                "test_id": tc.test_id,
                "input_data": tc.input_data,
                "expected_output": tc.expected_output,
                "explanation": tc.explanation,
            }
            for tc in problem.visible_test_cases
        ]

        return {
            "problem_id": problem.problem_id,
            "title": problem.title,
            "description": problem.description,
            "difficulty": problem.difficulty.value,
            "category": problem.category.value,
            "competencies": problem.competencies,
            "constraints": problem.constraints,
            "examples": problem.examples,
            "starter_code": problem.starter_code,
            "function_name": problem.function_name,
            "visible_test_cases": visible_tests,
            "expected_complexity": problem.expected_complexity,
            "time_limit_seconds": problem.time_limit_seconds,
            "memory_limit_mb": problem.memory_limit_mb,
            "citations": problem.citations,
        }

    async def run_code(
        self,
        user_id: str,
        problem_id: str,
        language: str,
        source_code: str,
    ) -> CodeExecutionResult:
        """Fast execution against visible/sample test cases ONLY. No score or persistent record created."""
        problem = get_problem_by_id(problem_id)
        if not problem:
            raise ValueError(f"Coding problem '{problem_id}' not found.")

        # Run only visible test cases
        return await self.sandbox.execute(
            language=language,
            source_code=source_code,
            function_name=problem.function_name,
            test_cases=problem.visible_test_cases,
        )

    async def submit_code(
        self,
        user_id: str,
        problem_id: str,
        language: str,
        source_code: str,
        interview_id: str | None,
        idempotency_key: str | None,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Runs full test suite (visible + hidden), evaluates code, and records submission in DB."""
        problem = get_problem_by_id(problem_id)
        if not problem:
            raise ValueError(f"Coding problem '{problem_id}' not found.")

        # 1. Server-Side Idempotency Protection
        cache_key = f"{user_id}:{problem_id}:{idempotency_key or 'default'}"
        now = time.time()
        last_submit = self._idempotency_cache.get(cache_key, 0.0)
        if now - last_submit < settings.CODE_SUBMISSION_RATE_LIMIT_SECONDS:
            raise ValueError("Duplicate submission detected. Please wait before submitting again.")
        self._idempotency_cache[cache_key] = now

        # 2. Execute against all tests (Visible + Hidden)
        all_tests = problem.visible_test_cases + problem.hidden_test_cases
        exec_result = await self.sandbox.execute(
            language=language,
            source_code=source_code,
            function_name=problem.function_name,
            test_cases=all_tests,
        )

        # 3. Evaluate Code Quality & Complexity (Phase 12 architecture)
        eval_result = self.evaluator.evaluate(
            problem=problem,
            language=language,
            source_code=source_code,
            exec_result=exec_result,
        )

        # 4. Resolve or Create Interview Session
        interview_uuid = None
        if interview_id:
            try:
                candidate_uuid = uuid.UUID(str(user_id))
                target_uuid = uuid.UUID(str(interview_id))
                stmt = select(Interview).where(
                    Interview.id == target_uuid,
                    Interview.user_id == candidate_uuid,
                )
                res = await db.execute(stmt)
                existing_interview = res.scalar_one_or_none()
                if existing_interview:
                    interview_uuid = existing_interview.id
            except Exception:
                interview_uuid = None

        if not interview_uuid:
            # Create a dedicated coding interview session
            new_interview = Interview(
                user_id=uuid.UUID(str(user_id)),
                title=f"Coding Assessment: {problem.title}",
                interview_mode=InterviewMode.CODING,
                difficulty_level=DifficultyLevel(problem.difficulty.value),
                status=InterviewStatus.COMPLETED,
                overall_score=eval_result.final_score,
            )
            db.add(new_interview)
            await db.flush()
            interview_uuid = new_interview.id
        else:
            # Update existing interview score
            existing_interview.overall_score = eval_result.final_score
            existing_interview.status = InterviewStatus.COMPLETED

        # 5. Resolve or Create Question Record
        q_stmt = select(Question).where(
            Question.interview_id == interview_uuid,
            Question.topic == problem.problem_id,
        )
        q_res = await db.execute(q_stmt)
        question_row = q_res.scalar_one_or_none()

        if not question_row:
            question_row = Question(
                interview_id=interview_uuid,
                order_index=1,
                category="coding",
                topic=problem.problem_id,
                difficulty=problem.difficulty.value,
                question_text=problem.title,
                context_notes=problem.description[:1000],
                ideal_answer_rubric=problem.expected_complexity.get("time", "O(N)"),
            )
            db.add(question_row)
            await db.flush()

        # 6. Map Execution Status to DB CodingSubmissionStatus
        db_status = CodingSubmissionStatus.SUBMITTED
        if exec_result.status == ExecutionStatus.PASSED:
            db_status = CodingSubmissionStatus.ACCEPTED
        elif exec_result.status == ExecutionStatus.TIME_LIMIT_EXCEEDED:
            db_status = CodingSubmissionStatus.TIME_LIMIT_EXCEEDED
        elif exec_result.status == ExecutionStatus.MEMORY_LIMIT_EXCEEDED:
            db_status = CodingSubmissionStatus.MEMORY_LIMIT_EXCEEDED
        elif exec_result.status in (ExecutionStatus.RUNTIME_ERROR, ExecutionStatus.COMPILE_ERROR):
            db_status = CodingSubmissionStatus.RUNTIME_ERROR
        elif exec_result.status == ExecutionStatus.FAILED:
            db_status = CodingSubmissionStatus.WRONG_ANSWER

        # 7. Persist CodingSubmission
        test_summary = {
            "passed": exec_result.passed_tests,
            "total": exec_result.total_tests,
            "status": exec_result.status.value,
            "execution_time_ms": exec_result.execution_time_ms,
            "test_results": [
                {
                    "test_id": tr.test_id,
                    "is_hidden": tr.is_hidden,
                    "passed": tr.passed,
                    "execution_time_ms": tr.execution_time_ms,
                    "actual_output": None if tr.is_hidden else tr.actual_output,
                    "expected_output": None if tr.is_hidden else tr.expected_output,
                    "error_message": tr.error_message,
                }
                for tr in exec_result.test_results
            ],
        }

        submission = CodingSubmission(
            interview_id=interview_uuid,
            question_id=question_row.id,
            language=language,
            submitted_code=source_code,
            status=db_status,
            execution_time_ms=exec_result.execution_time_ms,
            memory_used_mb=exec_result.memory_used_mb,
            test_cases_passed=exec_result.passed_tests,
            total_test_cases=exec_result.total_tests,
            test_results=test_summary,
        )
        db.add(submission)
        await db.flush()

        # 8. Persist Multi-Dimensional Evaluation (Phase 12)
        evaluation_row = Evaluation(
            interview_id=interview_uuid,
            question_id=question_row.id,
            correctness_score=eval_result.correctness_score,
            depth_score=eval_result.algorithmic_score,
            relevance_score=eval_result.complexity_score,
            problem_solving_score=eval_result.edge_case_score,
            communication_score=eval_result.code_quality_score,
            final_weighted_score=eval_result.final_score,
            feedback_summary=eval_result.feedback_summary,
            strengths=eval_result.strengths,
            weaknesses=eval_result.improvements,
            missing_points=[],
            model_answer=problem.reference_solutions.get(language, ""),
        )
        db.add(evaluation_row)
        await db.commit()

        # 9. Return Structured Result with Hidden Inputs Concealed
        return {
            "submission_id": str(submission.id),
            "interview_id": str(interview_uuid),
            "problem_id": problem.problem_id,
            "language": language,
            "status": exec_result.status.value,
            "passed_tests": exec_result.passed_tests,
            "total_tests": exec_result.total_tests,
            "execution_time_ms": exec_result.execution_time_ms,
            "error_message": exec_result.error_message,
            "test_results": test_summary["test_results"],
            "evaluation": {
                "correctness_score": eval_result.correctness_score,
                "algorithmic_score": eval_result.algorithmic_score,
                "complexity_score": eval_result.complexity_score,
                "edge_case_score": eval_result.edge_case_score,
                "code_quality_score": eval_result.code_quality_score,
                "final_score": eval_result.final_score,
                "feedback_summary": eval_result.feedback_summary,
                "strengths": eval_result.strengths,
                "improvements": eval_result.improvements,
                "complexity_analysis": eval_result.complexity_analysis,
                "evidence_ledger": eval_result.evidence_ledger,
            },
            "isolation_level": exec_result.isolation_level,
        }

    async def get_submission_history(
        self,
        user_id: str,
        interview_id: str | None,
        db: AsyncSession,
    ) -> list[dict[str, Any]]:
        """Retrieves candidate's submission history with ownership enforcement."""
        cand_uuid = uuid.UUID(str(user_id))
        query = (
            select(CodingSubmission, Interview)
            .join(Interview, CodingSubmission.interview_id == Interview.id)
            .where(Interview.user_id == cand_uuid)
            .order_by(desc(CodingSubmission.submitted_at))
        )
        if interview_id:
            try:
                target_uuid = uuid.UUID(str(interview_id))
                query = query.where(CodingSubmission.interview_id == target_uuid)
            except Exception:
                return []

        res = await db.execute(query)
        rows = res.all()

        submissions = []
        for sub, iv in rows:
            submissions.append(
                {
                    "submission_id": str(sub.id),
                    "interview_id": str(sub.interview_id),
                    "interview_title": iv.title,
                    "language": sub.language,
                    "status": sub.status.value,
                    "test_cases_passed": sub.test_cases_passed,
                    "total_test_cases": sub.total_test_cases,
                    "execution_time_ms": sub.execution_time_ms,
                    "submitted_at": sub.submitted_at.isoformat() if sub.submitted_at else None,
                }
            )
        return submissions

    async def get_submission_detail(
        self,
        user_id: str,
        submission_id: str,
        db: AsyncSession,
    ) -> dict[str, Any] | None:
        """Retrieves single submission details with strict cross-user isolation."""
        try:
            cand_uuid = uuid.UUID(str(user_id))
            sub_uuid = uuid.UUID(str(submission_id))
        except Exception:
            return None

        query = (
            select(CodingSubmission, Interview)
            .join(Interview, CodingSubmission.interview_id == Interview.id)
            .where(CodingSubmission.id == sub_uuid, Interview.user_id == cand_uuid)
        )
        res = await db.execute(query)
        row = res.first()
        if not row:
            return None

        sub, iv = row
        return {
            "submission_id": str(sub.id),
            "interview_id": str(sub.interview_id),
            "interview_title": iv.title,
            "language": sub.language,
            "source_code": sub.submitted_code,
            "status": sub.status.value,
            "test_cases_passed": sub.test_cases_passed,
            "total_test_cases": sub.total_test_cases,
            "execution_time_ms": sub.execution_time_ms,
            "test_results": sub.test_results,
            "submitted_at": sub.submitted_at.isoformat() if sub.submitted_at else None,
        }


# Singleton service instance
coding_service = CodingService()
