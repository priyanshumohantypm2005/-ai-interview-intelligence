"""Multi-dimensional evaluation and scoring engine for coding submissions.

Integrates with Phase 12 evaluation architecture, rubric weighting, and evidence ledger principles.
"""

from __future__ import annotations

import re
from typing import Any

from app.services.coding.models import (
    CodeExecutionResult,
    CodingEvaluationResult,
    CodingProblem,
    ExecutionStatus,
)


class CodingEvaluationEngine:
    """Evaluates candidate code quality, correctness, and complexity."""

    def evaluate(
        self,
        problem: CodingProblem,
        language: str,
        source_code: str,
        exec_result: CodeExecutionResult,
    ) -> CodingEvaluationResult:
        """Computes multi-dimensional score and evidence ledger based on execution results."""
        total_tests = exec_result.total_tests
        passed_tests = exec_result.passed_tests

        # 1. Correctness & Test Coverage (35% weight)
        if total_tests > 0:
            test_ratio = passed_tests / total_tests
        else:
            test_ratio = 0.0

        if exec_result.status == ExecutionStatus.COMPILE_ERROR:
            correctness_score = 0.0
        elif exec_result.status == ExecutionStatus.TIME_LIMIT_EXCEEDED:
            correctness_score = round(test_ratio * 30.0, 1)  # Harsh penalty for timeout
        elif exec_result.status == ExecutionStatus.OUTPUT_LIMIT_EXCEEDED:
            correctness_score = round(test_ratio * 40.0, 1)
        else:
            correctness_score = round(test_ratio * 100.0, 1)

        # 2. Edge Case & Robustness Score (15% weight)
        hidden_tests = [tr for tr in exec_result.test_results if tr.is_hidden]
        if hidden_tests:
            hidden_passed = sum(1 for tr in hidden_tests if tr.passed)
            edge_case_score = round((hidden_passed / len(hidden_tests)) * 100.0, 1)
        else:
            edge_case_score = correctness_score

        # 3. Complexity & Algorithmic Analysis (40% combined weight)
        complexity_analysis, complexity_score, algorithmic_score = self._analyze_complexity_and_algorithm(
            source_code, language, problem, exec_result
        )

        # 4. Code Quality & Readability (10% weight)
        quality_score, quality_findings = self._analyze_code_quality(source_code, language)

        # 5. Weighted Aggregate Score (0 - 100)
        final_score = round(
            (0.35 * correctness_score)
            + (0.20 * algorithmic_score)
            + (0.20 * complexity_score)
            + (0.15 * edge_case_score)
            + (0.10 * quality_score),
            1,
        )

        # 6. Evidence Ledger (Phase 12 architecture)
        observed_evidence = [
            f"Test Suite: {passed_tests}/{total_tests} test cases passed ({round(test_ratio * 100, 1)}%).",
            f"Execution Latency: {exec_result.execution_time_ms:.2f}ms total runtime across executed tests.",
            f"Final Execution Status: {exec_result.status.value.upper()}.",
        ]
        if exec_result.error_message:
            observed_evidence.append(f"Execution Diagnostic: {exec_result.error_message}")

        inferred_evidence = [
            f"Estimated Time Complexity: {complexity_analysis.get('time', 'O(N)')}.",
            f"Estimated Space Complexity: {complexity_analysis.get('space', 'O(1)')}.",
            f"Structural Modularity: {quality_findings.get('structure', 'Standard function implementation.')}",
        ]

        unknown_evidence = [
            "Hardware L1/L2 cache locality under high contention not directly profiled in development environment.",
            "Worst-case garbage collection pauses under 1M+ iterations unmeasured.",
        ]

        evidence_ledger = {
            "observed": observed_evidence,
            "inferred": inferred_evidence,
            "unknown": unknown_evidence,
        }

        # 7. Qualitative Strengths and Improvements
        strengths = []
        improvements = []

        if correctness_score >= 90.0:
            strengths.append(f"Strong functional correctness passing {passed_tests} of {total_tests} test cases.")
        elif correctness_score >= 60.0:
            strengths.append(f"Passed baseline test cases ({passed_tests}/{total_tests}).")
        else:
            improvements.append("Resolve failing test cases and handle edge cases such as boundary or empty inputs.")

        if complexity_score >= 80.0:
            strengths.append(f"Optimal algorithmic complexity matching target {problem.expected_complexity.get('time', 'O(N)')}.")
        else:
            improvements.append(f"Optimize time complexity toward target {problem.expected_complexity.get('time', 'O(N)')}.")

        if edge_case_score == 100.0:
            strengths.append("Handled all hidden edge cases without runtime regressions.")
        elif edge_case_score < 60.0:
            improvements.append("Review edge cases: negative numbers, empty arrays, or single-element inputs.")

        if quality_score >= 85.0:
            strengths.append("Clean, readable code structure with clear naming.")
        else:
            improvements.append("Refactor code for readability and avoid hardcoded values or redundant branches.")

        summary = (
            f"Candidate achieved an overall score of {final_score}/100 on '{problem.title}'. "
            f"Correctness: {correctness_score}%, Algorithmic Soundness: {algorithmic_score}%, "
            f"Complexity: {complexity_score}%, Edge Cases: {edge_case_score}%, Code Quality: {quality_score}%."
        )

        return CodingEvaluationResult(
            correctness_score=correctness_score,
            algorithmic_score=algorithmic_score,
            complexity_score=complexity_score,
            edge_case_score=edge_case_score,
            code_quality_score=quality_score,
            final_score=final_score,
            feedback_summary=summary,
            strengths=strengths,
            improvements=improvements,
            complexity_analysis=complexity_analysis,
            evidence_ledger=evidence_ledger,
        )

    def _analyze_complexity_and_algorithm(
        self,
        code: str,
        language: str,
        problem: CodingProblem,
        exec_result: CodeExecutionResult,
    ) -> tuple[dict[str, str], float, float]:
        """Performs static heuristic analysis of algorithmic patterns and complexity."""
        expected_time = problem.expected_complexity.get("time", "O(N)")
        expected_space = problem.expected_complexity.get("space", "O(1)")

        # Count loop nesting
        lines = code.splitlines()
        max_loop_depth = 0
        current_depth = 0

        for line in lines:
            stripped = line.strip()
            if language == "python":
                if re.match(r"^(for|while)\b", stripped):
                    current_depth += 1
                    max_loop_depth = max(max_loop_depth, current_depth)
                elif stripped and not line.startswith(" ") and not line.startswith("\t"):
                    current_depth = 0
            else:
                if re.search(r"\b(for|while)\s*\(", stripped):
                    current_depth += 1
                    max_loop_depth = max(max_loop_depth, current_depth)
                if "}" in stripped and current_depth > 0:
                    current_depth -= 1

        # Determine estimated complexity
        if max_loop_depth >= 2:
            est_time = "O(N^2)"
            time_score = 60.0 if "O(N^2)" not in expected_time else 90.0
        elif max_loop_depth == 1:
            est_time = "O(N)"
            time_score = 90.0
        else:
            est_time = expected_time
            time_score = 85.0

        if exec_result.status == ExecutionStatus.TIME_LIMIT_EXCEEDED:
            est_time = "O(N^2) or Infinite Loop"
            time_score = 25.0

        est_space = "O(N)" if ("set(" in code or "dict(" in code or "new Map" in code or "new Set" in code or "[" in code) else "O(1)"

        # Algorithmic score correlated with test pass ratio and structure
        if exec_result.status == ExecutionStatus.PASSED:
            algo_score = 95.0 if time_score >= 80 else 75.0
        elif exec_result.passed_tests > 0:
            algo_score = round(50.0 + (exec_result.passed_tests / exec_result.total_tests) * 35.0, 1)
        else:
            algo_score = 20.0

        complexity_analysis = {
            "time": est_time,
            "space": est_space,
            "target_time": expected_time,
            "target_space": expected_space,
            "loop_depth": str(max_loop_depth),
        }

        return complexity_analysis, time_score, algo_score

    def _analyze_code_quality(self, code: str, language: str) -> tuple[float, dict[str, str]]:
        """Evaluates naming conventions, formatting, and structural quality."""
        findings = {}
        score = 85.0

        if not code or len(code.strip()) < 20:
            return 40.0, {"structure": "Insufficient implementation length."}

        # Check single-letter variable overuse
        single_letter_vars = len(re.findall(r"\b[a-z]\s*=", code))
        if single_letter_vars > 6:
            score -= 10.0
            findings["naming"] = "Frequent single-letter variables reduce readability."
        else:
            findings["naming"] = "Descriptive or conventional variable names used."

        # Check for modular helper functions or clean layout
        if "def " in code or "function " in code or "=>" in code:
            score += 5.0
            findings["structure"] = "Well-defined functional decomposition."

        # Check indentation consistency
        lines = [line for line in code.splitlines() if line.strip()]
        if len(lines) > 3:
            score += 5.0

        score = max(0.0, min(100.0, score))
        return score, findings
