"""Domain models, data classes, and enums for Phase 15 Coding Interview & Secure Code Assessment."""

from __future__ import annotations

from dataclasses import dataclass, field
import enum
from typing import Any


class CodingLanguage(enum.StrEnum):
    """Supported candidate execution languages."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"


class ExecutionStatus(enum.StrEnum):
    """Execution status for candidate code runs and submissions."""

    QUEUED = "queued"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    COMPILE_ERROR = "compile_error"
    RUNTIME_ERROR = "runtime_error"
    TIME_LIMIT_EXCEEDED = "time_limit_exceeded"
    OUTPUT_LIMIT_EXCEEDED = "output_limit_exceeded"
    MEMORY_LIMIT_EXCEEDED = "memory_limit_exceeded"
    SYSTEM_ERROR = "system_error"


class CodingCategory(enum.StrEnum):
    """Algorithmic and problem domain categories."""

    ARRAYS = "arrays"
    STRINGS = "strings"
    HASH_MAPS = "hash_maps"
    STACKS_QUEUES = "stacks_queues"
    LINKED_LISTS = "linked_lists"
    TREES_GRAPHS = "trees_graphs"
    SLIDING_WINDOW = "sliding_window"
    DYNAMIC_PROGRAMMING = "dynamic_programming"
    SYSTEM_DESIGN_CODING = "system_design_coding"


class CodingDifficulty(enum.StrEnum):
    """Problem difficulty tiers."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


@dataclass(frozen=True)
class TestCase:
    """Individual test case definition."""

    __test__ = False
    test_id: str
    input_data: dict[str, Any]
    expected_output: Any
    is_hidden: bool = False
    explanation: str | None = None


@dataclass
class TestCaseResult:
    """Result of running code against a single test case."""

    __test__ = False
    test_id: str
    is_hidden: bool
    passed: bool
    execution_time_ms: float
    actual_output: Any = None
    expected_output: Any = None
    error_message: str | None = None


@dataclass
class CodeExecutionResult:
    """Consolidated outcome of running code across test cases."""

    status: ExecutionStatus
    passed_tests: int
    total_tests: int
    execution_time_ms: float
    memory_used_mb: float | None = None
    stdout: str = ""
    stderr: str = ""
    error_message: str | None = None
    test_results: list[TestCaseResult] = field(default_factory=list)
    limits_applied: dict[str, Any] = field(default_factory=dict)
    isolation_level: str = "DEVELOPMENT-ONLY / NOT PRODUCTION-VERIFIED"


@dataclass
class CodingProblem:
    """Canonical representation of a coding challenge."""

    problem_id: str
    title: str
    description: str
    difficulty: CodingDifficulty
    category: CodingCategory
    competencies: list[str]
    constraints: list[str]
    examples: list[dict[str, Any]]
    starter_code: dict[str, str]
    function_name: str
    visible_test_cases: list[TestCase]
    hidden_test_cases: list[TestCase]
    time_limit_seconds: float = 4.0
    memory_limit_mb: float = 256.0
    expected_complexity: dict[str, str] = field(default_factory=lambda: {"time": "O(N)", "space": "O(1)"})
    evaluation_rubric: dict[str, Any] = field(default_factory=dict)
    reference_solutions: dict[str, str] = field(default_factory=dict)
    citations: list[dict[str, Any]] | None = None


@dataclass
class CodingEvaluationResult:
    """Multi-dimensional scoring and qualitative feedback for code submission."""

    correctness_score: float  # 35% weight
    algorithmic_score: float  # 20% weight
    complexity_score: float   # 20% weight
    edge_case_score: float    # 15% weight
    code_quality_score: float # 10% weight
    final_score: float        # Weighted aggregate 0-100
    feedback_summary: str
    strengths: list[str]
    improvements: list[str]
    complexity_analysis: dict[str, str]
    evidence_ledger: dict[str, list[str]] = field(
        default_factory=lambda: {"observed": [], "inferred": [], "unknown": []}
    )
