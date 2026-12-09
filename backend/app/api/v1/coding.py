"""REST API endpoints for Phase 15 Coding Assessment and Execution."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models.user import User
from app.db.dependencies import get_db
from app.dependencies.auth import get_current_user
from app.schemas.coding import (
    CodeExecutionResponse,
    CodingProblemDetail,
    CodingProblemSummary,
    CodingSubmissionResponse,
    RunCodeRequest,
    SubmissionHistoryItem,
    SubmitCodeRequest,
)
from app.schemas.common import APIResponse
from app.services.coding.coding_service import coding_service

router = APIRouter(prefix="/coding", tags=["Coding Assessment"])


def _ensure_code_execution_enabled() -> None:
    """Fail fast with HTTP 503 when code execution is disabled for this deployment."""
    if not settings.CODE_EXECUTION_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Code execution is temporarily unavailable in this deployment.",
        )


@router.get(
    "/problems",
    response_model=APIResponse[list[CodingProblemSummary]],
    summary="List Coding Problems",
    description="Retrieve all catalog problems filtered by difficulty, category, or search query. Hidden tests are concealed.",
)
async def list_coding_problems(
    difficulty: str | None = Query(None, description="easy, medium, hard"),
    category: str | None = Query(None, description="arrays, strings, stacks_queues, etc."),
    query: str | None = Query(None, description="Search term across title or description"),
) -> APIResponse[list[CodingProblemSummary]]:
    problems = coding_service.list_problems(difficulty=difficulty, category=category, query=query)
    return APIResponse(success=True, data=problems)


@router.get(
    "/problems/{problem_id}",
    response_model=APIResponse[CodingProblemDetail],
    summary="Get Coding Problem",
    description="Retrieve problem description, constraints, starter code, and visible sample tests. Hidden tests are strictly concealed.",
)
async def get_coding_problem(problem_id: str) -> APIResponse[CodingProblemDetail]:
    problem = coding_service.get_problem(problem_id)
    if not problem:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Coding problem '{problem_id}' not found.",
        )
    return APIResponse(success=True, data=problem)


@router.post(
    "/run",
    response_model=APIResponse[CodeExecutionResponse],
    summary="Run Code Against Sample Tests",
    description="Execute candidate code against visible sample tests in an isolated development sandbox.",
)
async def run_code(
    payload: RunCodeRequest,
    current_user: User = Depends(get_current_user),
) -> APIResponse[CodeExecutionResponse]:
    _ensure_code_execution_enabled()
    try:
        exec_result = await coding_service.run_code(
            user_id=str(current_user.id),
            problem_id=payload.problem_id,
            language=payload.language,
            source_code=payload.source_code,
        )

        test_result_items = [
            {
                "test_id": tr.test_id,
                "is_hidden": tr.is_hidden,
                "passed": tr.passed,
                "execution_time_ms": tr.execution_time_ms,
                "actual_output": tr.actual_output,
                "expected_output": tr.expected_output,
                "error_message": tr.error_message,
            }
            for tr in exec_result.test_results
        ]

        data = {
            "status": exec_result.status.value,
            "passed_tests": exec_result.passed_tests,
            "total_tests": exec_result.total_tests,
            "execution_time_ms": exec_result.execution_time_ms,
            "stdout": exec_result.stdout,
            "stderr": exec_result.stderr,
            "error_message": exec_result.error_message,
            "test_results": test_result_items,
            "isolation_level": exec_result.isolation_level,
        }
        return APIResponse(success=True, data=data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Code execution encountered an internal error: {str(e)}",
        )


@router.post(
    "/submit",
    response_model=APIResponse[CodingSubmissionResponse],
    summary="Submit Code for Evaluation",
    description="Execute code against visible + hidden test cases, compute multi-dimensional score, and record submission.",
)
async def submit_code(
    payload: SubmitCodeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[CodingSubmissionResponse]:
    _ensure_code_execution_enabled()
    try:
        submission = await coding_service.submit_code(
            user_id=str(current_user.id),
            problem_id=payload.problem_id,
            language=payload.language,
            source_code=payload.source_code,
            interview_id=payload.interview_id,
            idempotency_key=payload.idempotency_key,
            db=db,
        )
        return APIResponse(success=True, data=submission)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Submission evaluation failed: {str(e)}",
        )


@router.get(
    "/submissions",
    response_model=APIResponse[list[SubmissionHistoryItem]],
    summary="List Candidate Submissions",
    description="Retrieve historical coding submissions with ownership enforcement.",
)
async def list_submissions(
    interview_id: str | None = Query(None, description="Optional interview ID filter"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[SubmissionHistoryItem]]:
    submissions = await coding_service.get_submission_history(
        user_id=str(current_user.id),
        interview_id=interview_id,
        db=db,
    )
    return APIResponse(success=True, data=submissions)


@router.get(
    "/submissions/{submission_id}",
    response_model=APIResponse[dict],
    summary="Get Submission Details",
    description="Retrieve detailed submission record with ownership enforcement.",
)
async def get_submission(
    submission_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict]:
    detail = await coding_service.get_submission_detail(
        user_id=str(current_user.id),
        submission_id=submission_id,
        db=db,
    )
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Submission '{submission_id}' not found or unauthorized.",
        )
    return APIResponse(success=True, data=detail)
