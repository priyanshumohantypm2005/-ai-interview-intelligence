"""Secure development execution engine for candidate code submissions.

DEVELOPMENT-ONLY IMPLEMENTATION:
Runs candidate code in disposable temporary directories with sanitized environment variables,
explicit process execution timeouts, stdout/stderr truncation limits, and virtualized path mapping.
Production deployments require stronger hardware/container virtualization (e.g. gVisor, Firecracker).
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
from typing import Any

from app.core.config import settings
from app.services.coding.models import (
    CodeExecutionResult,
    CodingLanguage,
    ExecutionStatus,
    TestCase,
    TestCaseResult,
)


class SecureExecutionEngine:
    """Orchestrates safe subprocess execution of candidate code."""

    def __init__(
        self,
        timeout_seconds: float | None = None,
        max_output_bytes: int | None = None,
        max_source_bytes: int | None = None,
        max_test_cases: int | None = None,
        sandbox_mode: str | None = None,
        docker_image: str | None = None,
    ):
        self.timeout_seconds = timeout_seconds or settings.CODE_EXECUTION_TIMEOUT_SECONDS
        self.max_output_bytes = max_output_bytes or settings.CODE_MAX_OUTPUT_BYTES
        self.max_source_bytes = max_source_bytes or settings.CODE_MAX_SOURCE_BYTES
        self.max_test_cases = max_test_cases or settings.CODE_MAX_TEST_CASES
        self.sandbox_mode = sandbox_mode or getattr(settings, "SANDBOX_MODE", "development_subprocess")
        self.docker_image = docker_image or getattr(settings, "SANDBOX_DOCKER_IMAGE", "ai-interview-sandbox:latest")

    def _get_limits_dict(self, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        """Construct limits dictionary reflecting active isolation boundaries."""
        limits: dict[str, Any] = {
            "timeout_seconds": self.timeout_seconds,
            "max_output_bytes": self.max_output_bytes,
            "max_source_bytes": self.max_source_bytes,
            "max_test_cases": self.max_test_cases,
            "sandbox_mode": self.sandbox_mode,
        }
        if self.sandbox_mode == "docker":
            limits.update({
                "sandbox_backend": "docker_isolated_container",
                "production_isolated": True,
                "network_isolated": True,
                "memory_limit": "256m",
                "cpu_limit": "0.5",
                "capabilities_dropped": "ALL",
                "docker_image": self.docker_image,
            })
        else:
            limits.update({
                "sandbox_backend": "development_subprocess",
                "production_isolated": False,
                "disclaimer": "DEVELOPMENT-ONLY / NOT PRODUCTION-VERIFIED",
            })
        if extra:
            limits.update(extra)
        return limits

    async def execute(
        self,
        language: str,
        source_code: str,
        function_name: str,
        test_cases: list[TestCase],
    ) -> CodeExecutionResult:
        """Executes candidate code against the specified test cases in an isolated subprocess."""
        # 1. Input Validation
        lang = str(language).lower().strip()
        if lang not in settings.CODE_ALLOWED_LANGUAGES:
            return CodeExecutionResult(
                status=ExecutionStatus.SYSTEM_ERROR,
                passed_tests=0,
                total_tests=len(test_cases),
                execution_time_ms=0.0,
                error_message=f"Unsupported language '{language}'. Allowed: {settings.CODE_ALLOWED_LANGUAGES}",
                limits_applied=self._get_limits_dict(),
            )

        if not source_code or not source_code.strip():
            return CodeExecutionResult(
                status=ExecutionStatus.FAILED,
                passed_tests=0,
                total_tests=len(test_cases),
                execution_time_ms=0.0,
                error_message="Source code cannot be empty.",
                limits_applied=self._get_limits_dict(),
            )

        if len(source_code.encode("utf-8")) > self.max_source_bytes:
            return CodeExecutionResult(
                status=ExecutionStatus.OUTPUT_LIMIT_EXCEEDED,
                passed_tests=0,
                total_tests=len(test_cases),
                execution_time_ms=0.0,
                error_message=f"Source code exceeds limit of {self.max_source_bytes} bytes.",
                limits_applied=self._get_limits_dict(),
            )

        if len(test_cases) > self.max_test_cases:
            return CodeExecutionResult(
                status=ExecutionStatus.SYSTEM_ERROR,
                passed_tests=0,
                total_tests=len(test_cases),
                execution_time_ms=0.0,
                error_message=f"Test case count ({len(test_cases)}) exceeds maximum limit of {self.max_test_cases}.",
                limits_applied=self._get_limits_dict(),
            )

        # 2. Temporary Working Directory
        temp_dir = tempfile.mkdtemp(prefix="code_sandbox_")
        try:
            if lang == CodingLanguage.PYTHON:
                return await self._execute_python(temp_dir, source_code, function_name, test_cases)
            elif lang == CodingLanguage.JAVASCRIPT:
                return await self._execute_javascript(temp_dir, source_code, function_name, test_cases)
            else:
                return CodeExecutionResult(
                    status=ExecutionStatus.SYSTEM_ERROR,
                    passed_tests=0,
                    total_tests=len(test_cases),
                    execution_time_ms=0.0,
                    error_message=f"Language execution handler not registered for '{lang}'.",
                )
        finally:
            # 3. Clean up directory completely
            try:
                shutil.rmtree(temp_dir, ignore_errors=True)
            except Exception:
                pass

    def _build_sanitized_env(self, temp_dir: str) -> dict[str, str]:
        """Creates a minimal environment dict stripped of sensitive host and app secrets."""
        safe_env: dict[str, str] = {
            "PATH": os.environ.get("PATH", ""),
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", "C:\\Windows"),
            "TEMP": temp_dir,
            "TMP": temp_dir,
            "PYTHONUNBUFFERED": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONIOENCODING": "utf-8",
        }
        # Explicitly scrub all secrets
        for secret_key in [
            "DATABASE_URL",
            "SECRET_KEY",
            "JWT_SECRET_KEY",
            "OPENAI_API_KEY",
            "GEMINI_API_KEY",
            "POSTGRES_PASSWORD",
            "POSTGRES_USER",
            "AWS_SECRET_ACCESS_KEY",
            "GITHUB_TOKEN",
        ]:
            safe_env.pop(secret_key, None)
        return safe_env

    def _normalize_error(self, raw_text: str, temp_dir: str, virtual_name: str) -> str:
        """Strips host filesystem paths from error traces and virtualizes them."""
        if not raw_text:
            return ""
        # Replace temp_dir with virtual path
        normalized = raw_text.replace(temp_dir, f"/sandbox")
        # Replace windows backslashes in paths
        normalized = re.sub(r"[A-Za-z]:\\[^ \n\r\t]+", f"/sandbox/{virtual_name}", normalized)
        return normalized.strip()

    async def _execute_python(
        self,
        temp_dir: str,
        source_code: str,
        function_name: str,
        test_cases: list[TestCase],
    ) -> CodeExecutionResult:
        """Executes candidate Python code using an isolated harness script."""
        solution_path = Path(temp_dir) / "solution.py"
        runner_path = Path(temp_dir) / "runner.py"

        solution_path.write_text(source_code, encoding="utf-8")

        # Serialized test cases for harness
        tc_payload = [
            {
                "test_id": tc.test_id,
                "input_data": tc.input_data,
                "expected_output": tc.expected_output,
            }
            for tc in test_cases
        ]

        runner_script = """import json
import sys
import time

try:
    import solution
except Exception as e:
    err_type = type(e).__name__
    print(json.dumps({"compile_error": f"Import/Syntax error: {err_type}: {str(e)}"}))
    sys.exit(0)

func_name = sys.argv[1]
if not hasattr(solution, func_name):
    print(json.dumps({"compile_error": f"Function '{func_name}' is not defined in solution"}))
    sys.exit(0)

target_func = getattr(solution, func_name)
if not callable(target_func):
    print(json.dumps({"compile_error": f"Attribute '{func_name}' is not callable"}))
    sys.exit(0)

test_cases_json = sys.argv[2]
test_cases = json.loads(test_cases_json)

results = []
for tc in test_cases:
    t_id = tc["test_id"]
    inp = tc["input_data"]
    expected = tc["expected_output"]
    start_t = time.perf_counter()
    try:
        if isinstance(inp, dict):
            out = target_func(**inp)
        elif isinstance(inp, list):
            out = target_func(*inp)
        else:
            out = target_func(inp)
        exec_ms = (time.perf_counter() - start_t) * 1000.0
        passed = (out == expected)
        results.append({
            "test_id": t_id,
            "passed": passed,
            "actual_output": out,
            "execution_time_ms": round(exec_ms, 3),
            "error": None
        })
    except Exception as err:
        exec_ms = (time.perf_counter() - start_t) * 1000.0
        results.append({
            "test_id": t_id,
            "passed": False,
            "actual_output": None,
            "execution_time_ms": round(exec_ms, 3),
            "error": f"{type(err).__name__}: {str(err)}"
        })

print(json.dumps({"results": results}))
"""
        runner_path.write_text(runner_script, encoding="utf-8")

        safe_env = self._build_sanitized_env(temp_dir)
        cmd = [
            sys.executable,
            "-X", "utf8",
            str(runner_path),
            function_name,
            json.dumps(tc_payload),
        ]

        return await self._run_process(cmd, temp_dir, "solution.py", test_cases)

    async def _execute_javascript(
        self,
        temp_dir: str,
        source_code: str,
        function_name: str,
        test_cases: list[TestCase],
    ) -> CodeExecutionResult:
        """Executes candidate JavaScript code using Node.js."""
        solution_path = Path(temp_dir) / "solution.js"
        runner_path = Path(temp_dir) / "runner.js"

        # Wrap candidate solution to export function if not explicitly exported
        wrapped_code = f"""
{source_code}

if (typeof module !== 'undefined' && module.exports) {{
  if (typeof {function_name} !== 'undefined') {{
    module.exports.{function_name} = {function_name};
  }}
}}
"""
        solution_path.write_text(wrapped_code, encoding="utf-8")

        tc_payload = [
            {
                "test_id": tc.test_id,
                "input_data": tc.input_data,
                "expected_output": tc.expected_output,
            }
            for tc in test_cases
        ]

        runner_script = """const fs = require('fs');
let solution;
try {
  solution = require('./solution.js');
} catch (err) {
  console.log(JSON.stringify({ compile_error: `Syntax/Load Error: ${err.message}` }));
  process.exit(0);
}

const funcName = process.argv[2];
const targetFunc = solution[funcName] || global[funcName];
if (typeof targetFunc !== 'function') {
  console.log(JSON.stringify({ compile_error: `Function '${funcName}' is not defined or exported in solution.js` }));
  process.exit(0);
}

const testCases = JSON.parse(process.argv[3]);
const results = [];

for (const tc of testCases) {
  const tId = tc.test_id;
  const inp = tc.input_data;
  const expected = tc.expected_output;
  const startT = process.hrtime.bigint();
  try {
    let out;
    if (Array.isArray(inp)) {
      out = targetFunc(...inp);
    } else if (typeof inp === 'object' && inp !== null) {
      out = targetFunc(...Object.values(inp));
    } else {
      out = targetFunc(inp);
    }
    const diffNs = Number(process.hrtime.bigint() - startT);
    const execMs = diffNs / 1000000;
    const passed = JSON.stringify(out) === JSON.stringify(expected);
    results.push({
      test_id: tId,
      passed,
      actual_output: out,
      execution_time_ms: Math.round(execMs * 1000) / 1000,
      error: null
    });
  } catch (err) {
    const diffNs = Number(process.hrtime.bigint() - startT);
    results.push({
      test_id: tId,
      passed: false,
      actual_output: null,
      execution_time_ms: Math.round(diffNs / 1000000 * 1000) / 1000,
      error: `${err.name}: ${err.message}`
    });
  }
}

console.log(JSON.stringify({ results }));
"""
        runner_path.write_text(runner_script, encoding="utf-8")

        safe_env = self._build_sanitized_env(temp_dir)
        cmd = [
            "node",
            str(runner_path),
            function_name,
            json.dumps(tc_payload),
        ]

        return await self._run_process(cmd, temp_dir, "solution.js", test_cases)

    async def _run_process(
        self,
        cmd: list[str],
        temp_dir: str,
        virtual_filename: str,
        test_cases: list[TestCase],
    ) -> CodeExecutionResult:
        """Spawns process, monitors execution with timeout, and parses JSON output."""
        start_wall_time = time.perf_counter()
        proc = None
        try:
            if self.sandbox_mode == "docker":
                container_script = f"/sandbox/{Path(cmd[1]).name}"
                exec_cmd = [
                    "docker", "run", "--rm",
                    "--network", "none",
                    "--read-only",
                    "--tmpfs", "/tmp:rw,size=32m",
                    "--memory=256m",
                    "--cpus=0.5",
                    "--user", "1001:1001",
                    "--cap-drop=ALL",
                    "-v", f"{os.path.abspath(temp_dir)}:/sandbox:ro",
                    "-w", "/sandbox",
                    self.docker_image,
                    cmd[0], container_script
                ] + cmd[2:]
                exec_env = None
            else:
                exec_cmd = cmd
                exec_env = self._build_sanitized_env(temp_dir)

            proc = await asyncio.create_subprocess_exec(
                *exec_cmd,
                cwd=temp_dir,
                env=exec_env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout_data, stderr_data = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=self.timeout_seconds,
                )
            except asyncio.TimeoutError:
                if proc:
                    try:
                        proc.kill()
                        await proc.wait()
                    except Exception:
                        pass
                elapsed_ms = (time.perf_counter() - start_wall_time) * 1000.0
                return CodeExecutionResult(
                    status=ExecutionStatus.TIME_LIMIT_EXCEEDED,
                    passed_tests=0,
                    total_tests=len(test_cases),
                    execution_time_ms=round(elapsed_ms, 2),
                    error_message=f"Time limit exceeded ({self.timeout_seconds}s). Process terminated.",
                    limits_applied=self._get_limits_dict(),
                )

            elapsed_ms = (time.perf_counter() - start_wall_time) * 1000.0
            raw_stdout = stdout_data.decode("utf-8", errors="replace") if stdout_data else ""
            raw_stderr = stderr_data.decode("utf-8", errors="replace") if stderr_data else ""

            cleaned_stderr = self._normalize_error(raw_stderr, temp_dir, virtual_filename)

            # Check if docker daemon runtime failed in docker mode
            if self.sandbox_mode == "docker" and proc.returncode != 0 and not raw_stdout:
                err_msg = (
                    "Production Docker sandbox execution failed. "
                    "Docker daemon may be unreachable or image is missing. "
                    f"Details: {cleaned_stderr or 'Command exited with code ' + str(proc.returncode)}"
                )
                return CodeExecutionResult(
                    status=ExecutionStatus.SYSTEM_ERROR,
                    passed_tests=0,
                    total_tests=len(test_cases),
                    execution_time_ms=round(elapsed_ms, 2),
                    stdout=raw_stdout,
                    stderr=cleaned_stderr,
                    error_message=err_msg,
                    limits_applied=self._get_limits_dict(),
                )

            # Check output size limits
            if len(raw_stdout.encode("utf-8")) > self.max_output_bytes:
                raw_stdout = raw_stdout[: self.max_output_bytes] + "\n... [STDOUT TRUNCATED]"
                return CodeExecutionResult(
                    status=ExecutionStatus.OUTPUT_LIMIT_EXCEEDED,
                    passed_tests=0,
                    total_tests=len(test_cases),
                    execution_time_ms=round(elapsed_ms, 2),
                    stdout=raw_stdout,
                    stderr=cleaned_stderr,
                    error_message=f"Output limit exceeded ({self.max_output_bytes} bytes).",
                    limits_applied=self._get_limits_dict(),
                )

            cleaned_stderr = self._normalize_error(raw_stderr, temp_dir, virtual_filename)

            # Parse JSON output from runner
            try:
                # Find the last valid JSON object line in stdout
                json_data = None
                for line in reversed(raw_stdout.strip().splitlines()):
                    line = line.strip()
                    if line.startswith("{") and line.endswith("}"):
                        try:
                            json_data = json.loads(line)
                            break
                        except Exception:
                            continue

                if json_data is None:
                    # Runner failed or crashed before printing JSON
                    err_msg = cleaned_stderr or "Execution failed without structured output."
                    return CodeExecutionResult(
                        status=ExecutionStatus.RUNTIME_ERROR,
                        passed_tests=0,
                        total_tests=len(test_cases),
                        execution_time_ms=round(elapsed_ms, 2),
                        stdout=raw_stdout,
                        stderr=cleaned_stderr,
                        error_message=err_msg,
                    )

                # Check for compile/import error reported by harness
                if "compile_error" in json_data:
                    return CodeExecutionResult(
                        status=ExecutionStatus.COMPILE_ERROR,
                        passed_tests=0,
                        total_tests=len(test_cases),
                        execution_time_ms=round(elapsed_ms, 2),
                        stdout=raw_stdout,
                        stderr=cleaned_stderr,
                        error_message=self._normalize_error(json_data["compile_error"], temp_dir, virtual_filename),
                    )

                # Process test results
                raw_results = json_data.get("results", [])
                results_map = {r["test_id"]: r for r in raw_results}
                test_results: list[TestCaseResult] = []
                passed_count = 0

                for tc in test_cases:
                    tc_res = results_map.get(tc.test_id)
                    if tc_res:
                        passed = bool(tc_res.get("passed", False))
                        if passed:
                            passed_count += 1
                        
                        # Conceal actual/expected output if hidden
                        act_out = None if tc.is_hidden else tc_res.get("actual_output")
                        exp_out = None if tc.is_hidden else tc.expected_output

                        test_results.append(
                            TestCaseResult(
                                test_id=tc.test_id,
                                is_hidden=tc.is_hidden,
                                passed=passed,
                                execution_time_ms=float(tc_res.get("execution_time_ms", 0.0)),
                                actual_output=act_out,
                                expected_output=exp_out,
                                error_message=tc_res.get("error"),
                            )
                        )
                    else:
                        test_results.append(
                            TestCaseResult(
                                test_id=tc.test_id,
                                is_hidden=tc.is_hidden,
                                passed=False,
                                execution_time_ms=0.0,
                                actual_output=None,
                                expected_output=None,
                                error_message="Test case was not executed.",
                            )
                        )

                # Determine overall status
                if passed_count == len(test_cases):
                    overall_status = ExecutionStatus.PASSED
                else:
                    # If any test had a runtime error
                    has_error = any(r.error_message for r in test_results)
                    overall_status = ExecutionStatus.RUNTIME_ERROR if has_error else ExecutionStatus.FAILED

                return CodeExecutionResult(
                    status=overall_status,
                    passed_tests=passed_count,
                    total_tests=len(test_cases),
                    execution_time_ms=round(elapsed_ms, 2),
                    stdout=raw_stdout,
                    stderr=cleaned_stderr,
                    test_results=test_results,
                    limits_applied=self._get_limits_dict(),
                )

            except Exception as parse_err:
                return CodeExecutionResult(
                    status=ExecutionStatus.SYSTEM_ERROR,
                    passed_tests=0,
                    total_tests=len(test_cases),
                    execution_time_ms=round(elapsed_ms, 2),
                    stdout=raw_stdout,
                    stderr=cleaned_stderr,
                    error_message=f"Failed to parse execution results: {str(parse_err)}",
                    limits_applied=self._get_limits_dict(),
                )

        except Exception as spawn_err:
            elapsed_ms = (time.perf_counter() - start_wall_time) * 1000.0
            error_msg = f"Process launch error: {str(spawn_err)}"
            if self.sandbox_mode == "docker":
                error_msg = (
                    "Production Docker sandbox execution failed: "
                    f"{str(spawn_err)}. System refuses to fall back to unisolated host execution."
                )
            return CodeExecutionResult(
                status=ExecutionStatus.SYSTEM_ERROR,
                passed_tests=0,
                total_tests=len(test_cases),
                execution_time_ms=round(elapsed_ms, 2),
                error_message=error_msg,
                limits_applied=self._get_limits_dict(),
            )
        finally:
            if proc and proc.returncode is None:
                try:
                    proc.kill()
                except Exception:
                    pass
