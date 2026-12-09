"""Automated test suite for Phase 15: Coding Interview & Secure Code Assessment System."""

import asyncio
import time
from unittest.mock import AsyncMock
import uuid
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings, settings
from app.db.base import Base
from app.db.dependencies import get_db
from app.db.models.coding_submission import CodingSubmission
from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.db.models.user import User
from app.db.types import UserRole
from app.dependencies.auth import get_current_user
from app.main import app
from app.services.coding.coding_service import coding_service
from app.services.coding.evaluator import CodingEvaluationEngine
from app.services.coding.models import (
    CodeExecutionResult,
    CodingDifficulty,
    CodingLanguage,
    ExecutionStatus,
    TestCase,
)
from app.services.coding.problem_bank import (
    CODING_PROBLEMS,
    get_all_problems,
    get_problem_by_id,
)
from app.services.coding.sandbox import SecureExecutionEngine


@pytest.fixture
async def test_db_session():
    """Create in-memory SQLite database session for unit and API tests."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def user_a():
    return User(
        id=uuid.uuid4(),
        email="candidate.a.coding@example.com",
        hashed_password="hashed_pw_a",
        role=UserRole.CANDIDATE,
        is_active=True,
    )


@pytest.fixture
def user_b():
    return User(
        id=uuid.uuid4(),
        email="candidate.b.coding@example.com",
        hashed_password="hashed_pw_b",
        role=UserRole.CANDIDATE,
        is_active=True,
    )


@pytest.mark.asyncio
async def test_problem_catalog_structure():
    """Verifies all catalog problems have valid structures, constraints, and starter code."""
    problems = get_all_problems()
    assert len(problems) >= 8

    for p in problems:
        assert p.problem_id
        assert p.title
        assert p.description
        assert p.difficulty in (CodingDifficulty.EASY, CodingDifficulty.MEDIUM, CodingDifficulty.HARD)
        assert len(p.constraints) > 0
        assert len(p.examples) > 0
        assert "python" in p.starter_code
        assert "javascript" in p.starter_code
        assert p.function_name
        assert len(p.visible_test_cases) > 0
        assert len(p.hidden_test_cases) > 0
        assert "python" in p.reference_solutions
        assert "javascript" in p.reference_solutions


@pytest.mark.asyncio
async def test_reference_solutions_all_pass():
    """Validates that reference solutions in Python pass 100% of visible and hidden tests."""
    engine = SecureExecutionEngine(timeout_seconds=5.0)
    for p in get_all_problems():
        py_solution = p.reference_solutions["python"]
        all_tests = p.visible_test_cases + p.hidden_test_cases

        result = await engine.execute(
            language="python",
            source_code=py_solution,
            function_name=p.function_name,
            test_cases=all_tests,
        )
        assert result.status == ExecutionStatus.PASSED, (
            f"Reference solution for '{p.problem_id}' failed: {result.error_message}. Tests: {result.test_results}"
        )
        assert result.passed_tests == len(all_tests)


@pytest.mark.asyncio
async def test_reference_solutions_javascript_all_pass():
    """Validates that reference solutions in JavaScript pass 100% of test cases."""
    engine = SecureExecutionEngine(timeout_seconds=5.0)
    sample_ids = ["two-sum", "valid-parentheses", "longest-substring"]
    for pid in sample_ids:
        p = get_problem_by_id(pid)
        assert p is not None
        js_solution = p.reference_solutions["javascript"]
        all_tests = p.visible_test_cases + p.hidden_test_cases

        result = await engine.execute(
            language="javascript",
            source_code=js_solution,
            function_name=p.function_name,
            test_cases=all_tests,
        )
        assert result.status == ExecutionStatus.PASSED, (
            f"JS solution for '{pid}' failed: {result.error_message}"
        )
        assert result.passed_tests == len(all_tests)


@pytest.mark.asyncio
async def test_visible_test_cases_vs_hidden_test_protection():
    """Ensures public problem lookup conceals hidden tests and reference solutions."""
    problem_dict = coding_service.get_problem("two-sum")
    assert problem_dict is not None
    assert "visible_test_cases" in problem_dict
    assert "hidden_test_cases" not in problem_dict
    assert "reference_solutions" not in problem_dict

    for vt in problem_dict["visible_test_cases"]:
        assert "input_data" in vt
        assert "expected_output" in vt


@pytest.mark.asyncio
async def test_python_execution_correct_code():
    """Verifies that a correct Python solution executes successfully and returns PASSED."""
    engine = SecureExecutionEngine()
    code = """def two_sum(nums, target):
    seen = {}
    for i, n in enumerate(nums):
        diff = target - n
        if diff in seen:
            return [seen[diff], i]
        seen[n] = i
    return []
"""
    tests = [
        TestCase(test_id="t1", input_data={"nums": [2, 7, 11, 15], "target": 9}, expected_output=[0, 1]),
        TestCase(test_id="t2", input_data={"nums": [3, 2, 4], "target": 6}, expected_output=[1, 2]),
    ]
    res = await engine.execute("python", code, "two_sum", tests)
    assert res.status == ExecutionStatus.PASSED
    assert res.passed_tests == 2
    assert res.total_tests == 2
    assert res.execution_time_ms >= 0.0


@pytest.mark.asyncio
async def test_python_execution_incorrect_code():
    """Verifies that an incorrect solution reports FAILED and reflects test counts."""
    engine = SecureExecutionEngine()
    code = """def two_sum(nums, target):
    return [0, 0]
"""
    tests = [
        TestCase(test_id="t1", input_data={"nums": [2, 7, 11, 15], "target": 9}, expected_output=[0, 1]),
    ]
    res = await engine.execute("python", code, "two_sum", tests)
    assert res.status == ExecutionStatus.FAILED
    assert res.passed_tests == 0
    assert res.total_tests == 1
    assert res.test_results[0].passed is False


@pytest.mark.asyncio
async def test_python_execution_compile_error():
    """Verifies syntax errors result in COMPILE_ERROR without exposing local host paths."""
    engine = SecureExecutionEngine()
    bad_code = "def two_sum(nums, target) return [0, 1]"
    tests = [TestCase(test_id="t1", input_data={"nums": [2, 7], "target": 9}, expected_output=[0, 1])]
    res = await engine.execute("python", bad_code, "two_sum", tests)
    assert res.status == ExecutionStatus.COMPILE_ERROR
    assert res.passed_tests == 0
    assert "C:\\" not in str(res.error_message)


@pytest.mark.asyncio
async def test_python_execution_runtime_error():
    """Verifies unhandled runtime exceptions return RUNTIME_ERROR."""
    engine = SecureExecutionEngine()
    code = """def two_sum(nums, target):
    return 1 / 0
"""
    tests = [TestCase(test_id="t1", input_data={"nums": [2, 7], "target": 9}, expected_output=[0, 1])]
    res = await engine.execute("python", code, "two_sum", tests)
    assert res.status == ExecutionStatus.RUNTIME_ERROR
    assert "ZeroDivisionError" in str(res.test_results[0].error_message)


@pytest.mark.asyncio
async def test_python_execution_timeout():
    """Verifies infinite loops trigger TIME_LIMIT_EXCEEDED and kill process."""
    engine = SecureExecutionEngine(timeout_seconds=1.5)
    code = """def two_sum(nums, target):
    while True:
        pass
"""
    tests = [TestCase(test_id="t1", input_data={"nums": [2, 7], "target": 9}, expected_output=[0, 1])]
    res = await engine.execute("python", code, "two_sum", tests)
    assert res.status == ExecutionStatus.TIME_LIMIT_EXCEEDED
    assert "Time limit exceeded" in str(res.error_message)


@pytest.mark.asyncio
async def test_python_execution_output_limit():
    """Verifies excessive stdout generation triggers OUTPUT_LIMIT_EXCEEDED."""
    engine = SecureExecutionEngine(max_output_bytes=2000)
    code = """def two_sum(nums, target):
    print("A" * 10000)
    return [0, 1]
"""
    tests = [TestCase(test_id="t1", input_data={"nums": [2, 7], "target": 9}, expected_output=[0, 1])]
    res = await engine.execute("python", code, "two_sum", tests)
    assert res.status == ExecutionStatus.OUTPUT_LIMIT_EXCEEDED
    assert "Output limit exceeded" in str(res.error_message)


@pytest.mark.asyncio
async def test_python_execution_recursion_explosion():
    """Verifies recursion depth limit triggers runtime error gracefully."""
    engine = SecureExecutionEngine()
    code = """def two_sum(nums, target):
    def rec(x):
        return rec(x + 1)
    return rec(0)
"""
    tests = [TestCase(test_id="t1", input_data={"nums": [2, 7], "target": 9}, expected_output=[0, 1])]
    res = await engine.execute("python", code, "two_sum", tests)
    assert res.status == ExecutionStatus.RUNTIME_ERROR
    assert "RecursionError" in str(res.test_results[0].error_message)


@pytest.mark.asyncio
async def test_javascript_execution_correct_code():
    """Verifies Node.js JavaScript execution works properly for valid code."""
    engine = SecureExecutionEngine()
    code = """function two_sum(nums, target) {
  const map = new Map();
  for (let i = 0; i < nums.length; i++) {
    const diff = target - nums[i];
    if (map.has(diff)) {
      return [map.get(diff), i];
    }
    map.set(nums[i], i);
  }
  return [];
}
"""
    tests = [TestCase(test_id="t1", input_data={"nums": [2, 7], "target": 9}, expected_output=[0, 1])]
    res = await engine.execute("javascript", code, "two_sum", tests)
    assert res.status == ExecutionStatus.PASSED
    assert res.passed_tests == 1


@pytest.mark.asyncio
async def test_javascript_execution_runtime_error():
    """Verifies JavaScript runtime exceptions return RUNTIME_ERROR."""
    engine = SecureExecutionEngine()
    code = """function two_sum(nums, target) {
  throw new Error("Custom JS Exception");
}
"""
    tests = [TestCase(test_id="t1", input_data={"nums": [2, 7], "target": 9}, expected_output=[0, 1])]
    res = await engine.execute("javascript", code, "two_sum", tests)
    assert res.status == ExecutionStatus.RUNTIME_ERROR
    assert "Custom JS Exception" in str(res.test_results[0].error_message)


@pytest.mark.asyncio
async def test_security_filesystem_and_env_isolation():
    """Verifies candidate execution environment has scrubbed secrets and virtualized paths."""
    engine = SecureExecutionEngine()
    code = """import os

def two_sum(nums, target):
    for secret in ["DATABASE_URL", "SECRET_KEY", "JWT_SECRET_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY"]:
        if secret in os.environ and os.environ[secret]:
            return [-999, -999]
    return [0, 1]
"""
    tests = [TestCase(test_id="t1", input_data={"nums": [2, 7], "target": 9}, expected_output=[0, 1])]
    res = await engine.execute("python", code, "two_sum", tests)
    assert res.status == ExecutionStatus.PASSED
    assert res.passed_tests == 1


@pytest.mark.asyncio
async def test_oversized_source_rejected():
    """Rejects source code exceeding size limit."""
    engine = SecureExecutionEngine(max_source_bytes=1000)
    huge_code = "# Comment\n" * 200
    tests = [TestCase(test_id="t1", input_data={"nums": [2, 7], "target": 9}, expected_output=[0, 1])]
    res = await engine.execute("python", huge_code, "two_sum", tests)
    assert res.status == ExecutionStatus.OUTPUT_LIMIT_EXCEEDED
    assert "exceeds limit" in str(res.error_message)


@pytest.mark.asyncio
async def test_empty_source_rejected():
    """Rejects empty or whitespace source code."""
    engine = SecureExecutionEngine()
    res = await engine.execute("python", "   \n\t  ", "two_sum", [])
    assert res.status == ExecutionStatus.FAILED
    assert "empty" in str(res.error_message).lower()


@pytest.mark.asyncio
async def test_unsupported_language_rejected():
    """Rejects non-allowed language run requests."""
    engine = SecureExecutionEngine()
    res = await engine.execute("ruby", "puts 'hello'", "run", [])
    assert res.status == ExecutionStatus.SYSTEM_ERROR
    assert "Unsupported language" in str(res.error_message)


@pytest.mark.asyncio
async def test_submission_idempotency_throttling(test_db_session, user_a):
    """Prevents duplicate submissions within rate limit window."""
    user_id = str(user_a.id)
    problem_id = "two-sum"
    coding_service._idempotency_cache.clear()

    # Pre-populate cache with recent timestamp
    coding_service._idempotency_cache[f"{user_id}:{problem_id}:key-1"] = time.time()
    with pytest.raises(ValueError, match="Duplicate submission"):
        await coding_service.submit_code(
            user_id=user_id,
            problem_id=problem_id,
            language="python",
            source_code="def two_sum(nums, target): return [0, 1]",
            interview_id=None,
            idempotency_key="key-1",
            db=test_db_session,
        )


@pytest.mark.asyncio
async def test_coding_evaluation_scoring_rubric():
    """Verifies the multi-dimensional coding rubric (correctness, algorithm, complexity, edge cases, quality)."""
    evaluator = CodingEvaluationEngine()
    problem = get_problem_by_id("two-sum")
    assert problem is not None

    exec_res = CodeExecutionResult(
        status=ExecutionStatus.PASSED,
        passed_tests=6,
        total_tests=6,
        execution_time_ms=12.5,
        test_results=[],
    )
    code = """def two_sum(nums: list[int], target: int) -> list[int]:
    seen = {}
    for i, num in enumerate(nums):
        comp = target - num
        if comp in seen:
            return [seen[comp], i]
        seen[num] = i
    return []
"""
    eval_res = evaluator.evaluate(problem, "python", code, exec_res)
    assert eval_res.correctness_score == 100.0
    assert eval_res.complexity_score >= 80.0
    assert eval_res.final_score >= 85.0
    assert len(eval_res.strengths) > 0
    assert "observed" in eval_res.evidence_ledger
    assert "inferred" in eval_res.evidence_ledger
    assert "unknown" in eval_res.evidence_ledger


@pytest.mark.asyncio
async def test_rag_grounded_problem_has_citations():
    """Verifies that RAG-grounded coding challenges retain citations to ingested sources."""
    problem = get_problem_by_id("rate-limiter-sliding-window")
    assert problem is not None
    assert problem.citations is not None
    assert len(problem.citations) >= 1
    assert "CloudScale Dynamics" in problem.citations[0]["source_title"]


@pytest.mark.asyncio
async def test_api_coding_problems_endpoint():
    """Tests GET /api/v1/coding/problems and GET /api/v1/coding/problems/{id} via FastAPI client."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/coding/problems")
        assert res.status_code == 200
        data = res.json()["data"]
        assert len(data) >= 8

        single_res = await ac.get("/api/v1/coding/problems/two-sum")
        assert single_res.status_code == 200
        pdata = single_res.json()["data"]
        assert pdata["problem_id"] == "two-sum"
        assert "visible_test_cases" in pdata
        assert "hidden_test_cases" not in pdata


@pytest.mark.asyncio
async def test_api_run_code_endpoint(user_a):
    """Tests POST /api/v1/coding/run executing sample tests without persistence."""
    app.dependency_overrides[get_current_user] = lambda: user_a

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        payload = {
            "problem_id": "two-sum",
            "language": "python",
            "source_code": "def two_sum(nums, target): return [0, 1]",
        }
        res = await ac.post("/api/v1/coding/run", json=payload)
        assert res.status_code == 200
        data = res.json()["data"]
        assert data["status"] in ("passed", "failed")
        assert "test_results" in data
        assert data["isolation_level"] == "DEVELOPMENT-ONLY / NOT PRODUCTION-VERIFIED"

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_api_submit_code_persistence_and_auth(test_db_session, user_a):
    """Tests POST /api/v1/coding/submit creating CodingSubmission and Evaluation records."""
    test_db_session.add(user_a)
    await test_db_session.commit()

    app.dependency_overrides[get_current_user] = lambda: user_a
    app.dependency_overrides[get_db] = lambda: test_db_session

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        py_sol = get_problem_by_id("two-sum").reference_solutions["python"]
        payload = {
            "problem_id": "two-sum",
            "language": "python",
            "source_code": py_sol,
            "idempotency_key": "api-submit-key-1",
        }
        res = await ac.post("/api/v1/coding/submit", json=payload)
        assert res.status_code == 200
        data = res.json()["data"]
        assert data["status"] == "passed"
        assert data["evaluation"]["final_score"] >= 80.0
        submission_id = data["submission_id"]

        # Test GET /api/v1/coding/submissions
        list_res = await ac.get("/api/v1/coding/submissions")
        assert list_res.status_code == 200
        submissions = list_res.json()["data"]
        assert any(s["submission_id"] == submission_id for s in submissions)

        # Test GET /api/v1/coding/submissions/{id}
        detail_res = await ac.get(f"/api/v1/coding/submissions/{submission_id}")
        assert detail_res.status_code == 200
        assert detail_res.json()["data"]["submission_id"] == submission_id

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_api_cross_user_isolation(test_db_session, user_a, user_b):
    """Verifies User B cannot access User A's coding submission."""
    test_db_session.add_all([user_a, user_b])
    await test_db_session.commit()

    app.dependency_overrides[get_db] = lambda: test_db_session

    # User A submits
    app.dependency_overrides[get_current_user] = lambda: user_a
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        py_sol = get_problem_by_id("two-sum").reference_solutions["python"]
        sub_res = await ac.post(
            "/api/v1/coding/submit",
            json={"problem_id": "two-sum", "language": "python", "source_code": py_sol, "idempotency_key": "user_a_key"},
        )
        sub_id = sub_res.json()["data"]["submission_id"]

    # User B attempts to view User A's submission
    app.dependency_overrides[get_current_user] = lambda: user_b
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        unauth_res = await ac.get(f"/api/v1/coding/submissions/{sub_id}")
        assert unauth_res.status_code == 404
        err_body = unauth_res.json()
        error_msg = err_body.get("error", {}).get("message", "") if isinstance(err_body.get("error"), dict) else err_body.get("detail", "")
        assert "not found or unauthorized" in error_msg.lower()

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_api_run_code_disabled_returns_503(monkeypatch, user_a):
    """Verifies POST /api/v1/coding/run returns HTTP 503 without executing code when disabled."""
    monkeypatch.setattr(settings, "CODE_EXECUTION_ENABLED", False)
    run_mock = AsyncMock()
    sandbox_mock = AsyncMock()
    monkeypatch.setattr(coding_service, "run_code", run_mock)
    monkeypatch.setattr(coding_service.sandbox, "execute", sandbox_mock)

    app.dependency_overrides[get_current_user] = lambda: user_a
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            res = await ac.post(
                "/api/v1/coding/run",
                json={
                    "problem_id": "two-sum",
                    "language": "python",
                    "source_code": "def two_sum(nums, target): return [0, 1]",
                },
            )
            assert res.status_code == 503
            body = res.json()
            assert body["success"] is False
            assert "temporarily unavailable" in body["error"]["message"].lower()
            run_mock.assert_not_awaited()
            sandbox_mock.assert_not_awaited()

            # Problem listing and details remain operational
            list_res = await ac.get("/api/v1/coding/problems")
            assert list_res.status_code == 200
            detail_res = await ac.get("/api/v1/coding/problems/two-sum")
            assert detail_res.status_code == 200
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_api_submit_code_disabled_returns_503_without_db_changes(
    monkeypatch, test_db_session, user_a
):
    """Verifies POST /api/v1/coding/submit returns HTTP 503 without execution or DB writes when disabled."""
    test_db_session.add(user_a)
    await test_db_session.commit()

    app.dependency_overrides[get_current_user] = lambda: user_a
    app.dependency_overrides[get_db] = lambda: test_db_session

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # First create a legitimate submission while enabled to verify history/detail stay functional
            py_sol = get_problem_by_id("two-sum").reference_solutions["python"]
            enabled_res = await ac.post(
                "/api/v1/coding/submit",
                json={
                    "problem_id": "two-sum",
                    "language": "python",
                    "source_code": py_sol,
                    "idempotency_key": "enabled-before-disable",
                },
            )
            assert enabled_res.status_code == 200
            existing_submission_id = enabled_res.json()["data"]["submission_id"]

            # Disable code execution and spy on execution/submission methods
            monkeypatch.setattr(settings, "CODE_EXECUTION_ENABLED", False)
            submit_mock = AsyncMock()
            sandbox_mock = AsyncMock()
            monkeypatch.setattr(coding_service, "submit_code", submit_mock)
            monkeypatch.setattr(coding_service.sandbox, "execute", sandbox_mock)

            disabled_res = await ac.post(
                "/api/v1/coding/submit",
                json={
                    "problem_id": "two-sum",
                    "language": "python",
                    "source_code": py_sol,
                    "idempotency_key": "disabled-submit-attempt",
                },
            )
            assert disabled_res.status_code == 503
            body = disabled_res.json()
            assert body["success"] is False
            assert "temporarily unavailable" in body["error"]["message"].lower()
            submit_mock.assert_not_awaited()
            sandbox_mock.assert_not_awaited()

            # Verify no extra DB rows were created when disabled
            submission_count = (
                await test_db_session.execute(select(func.count(CodingSubmission.id)))
            ).scalar_one()
            interview_count = (
                await test_db_session.execute(select(func.count(Interview.id)))
            ).scalar_one()
            evaluation_count = (
                await test_db_session.execute(select(func.count(Evaluation.id)))
            ).scalar_one()
            assert submission_count == 1
            assert interview_count == 1
            assert evaluation_count == 1

            # Verify read endpoints remain operational while execution is disabled
            history_res = await ac.get("/api/v1/coding/submissions")
            assert history_res.status_code == 200
            assert len(history_res.json()["data"]) == 1

            detail_res = await ac.get(f"/api/v1/coding/submissions/{existing_submission_id}")
            assert detail_res.status_code == 200
            assert detail_res.json()["data"]["submission_id"] == existing_submission_id
    finally:
        app.dependency_overrides.clear()
