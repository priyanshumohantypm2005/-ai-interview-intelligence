"""Pydantic request and response schemas for Phase 15 Coding Assessment."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class CodingProblemSummary(BaseModel):
    """Public summary of a coding problem for catalogs and listings."""

    model_config = ConfigDict(from_attributes=True)

    problem_id: str
    title: str
    difficulty: str
    category: str
    competencies: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    expected_complexity: dict[str, str] = Field(default_factory=dict)
    citations: list[dict[str, Any]] | None = None


class VisibleTestCase(BaseModel):
    """Public visible sample test case."""

    model_config = ConfigDict(from_attributes=True)

    test_id: str
    input_data: dict[str, Any]
    expected_output: Any
    explanation: str | None = None


class CodingProblemDetail(BaseModel):
    """Full detail of a coding challenge (strictly concealing hidden tests and solutions)."""

    model_config = ConfigDict(from_attributes=True)

    problem_id: str
    title: str
    description: str
    difficulty: str
    category: str
    competencies: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    examples: list[dict[str, Any]] = Field(default_factory=list)
    starter_code: dict[str, str] = Field(default_factory=dict)
    function_name: str
    visible_test_cases: list[VisibleTestCase] = Field(default_factory=list)
    expected_complexity: dict[str, str] = Field(default_factory=dict)
    time_limit_seconds: float = 4.0
    memory_limit_mb: float = 256.0
    citations: list[dict[str, Any]] | None = None


class RunCodeRequest(BaseModel):
    """Request model for testing code against visible test cases."""

    problem_id: str = Field(..., min_length=1)
    language: str = Field(..., min_length=1)
    source_code: str = Field(..., min_length=1)


class TestCaseResultItem(BaseModel):
    """Individual test outcome representation."""

    test_id: str
    is_hidden: bool
    passed: bool
    execution_time_ms: float
    actual_output: Any = None
    expected_output: Any = None
    error_message: str | None = None


class CodeExecutionResponse(BaseModel):
    """Execution output from running sample tests."""

    status: str
    passed_tests: int
    total_tests: int
    execution_time_ms: float
    stdout: str = ""
    stderr: str = ""
    error_message: str | None = None
    test_results: list[TestCaseResultItem] = Field(default_factory=list)
    isolation_level: str = "DEVELOPMENT-ONLY / NOT PRODUCTION-VERIFIED"


class SubmitCodeRequest(BaseModel):
    """Request model for submitting code for final scoring against all test cases."""

    problem_id: str = Field(..., min_length=1)
    language: str = Field(..., min_length=1)
    source_code: str = Field(..., min_length=1)
    interview_id: str | None = None
    idempotency_key: str | None = None


class CodingEvaluationDetail(BaseModel):
    """Multi-dimensional scoring and qualitative feedback."""

    correctness_score: float
    algorithmic_score: float
    complexity_score: float
    edge_case_score: float
    code_quality_score: float
    final_score: float
    feedback_summary: str
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    complexity_analysis: dict[str, str] = Field(default_factory=dict)
    evidence_ledger: dict[str, list[str]] = Field(default_factory=dict)


class CodingSubmissionResponse(BaseModel):
    """Comprehensive submission result with evaluation and masked hidden tests."""

    submission_id: str
    interview_id: str
    problem_id: str
    language: str
    status: str
    passed_tests: int
    total_tests: int
    execution_time_ms: float
    error_message: str | None = None
    test_results: list[TestCaseResultItem] = Field(default_factory=list)
    evaluation: CodingEvaluationDetail
    isolation_level: str = "DEVELOPMENT-ONLY / NOT PRODUCTION-VERIFIED"


class SubmissionHistoryItem(BaseModel):
    """Summary item in a candidate's submission history."""

    submission_id: str
    interview_id: str
    interview_title: str
    language: str
    status: str
    test_cases_passed: int
    total_test_cases: int
    execution_time_ms: float | None = None
    submitted_at: str | None = None
