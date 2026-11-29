from __future__ import annotations

import time
import unittest

from pytutor import PROBLEMS, evaluate_submission


class TestEvaluatorAndSandbox(unittest.TestCase):
    def test_all_problem_bank_reference_solutions_score_100(self) -> None:
        self.assertEqual(len(PROBLEMS), 5)
        for problem_id, spec in PROBLEMS.items():
            with self.subTest(problem_id=problem_id):
                report = evaluate_submission(problem_id, spec.reference_solution)
                self.assertEqual(report.verdict, "Accepted")
                self.assertEqual(report.score, 100)
                assert report.sandbox_result is not None
                self.assertEqual(
                    report.sandbox_result.passed_count,
                    report.sandbox_result.total_count,
                )

    def test_optimal_two_sum_scores_100_with_bilingual_praise(self) -> None:
        code = (
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    seen: dict[int, int] = {}\n"
            "    for idx, num in enumerate(nums):\n"
            "        if target - num in seen:\n"
            "            return [seen[target - num], idx]\n"
            "        seen[num] = idx\n"
            "    return []\n"
        )
        report = evaluate_submission("two_sum", code)
        self.assertEqual(report.verdict, "Accepted")
        self.assertEqual(report.score, 100)
        self.assertIn("100/100", report.feedback["en"].headline)
        self.assertIn("100/100", report.feedback["pt-BR"].headline)

    def test_suboptimal_nested_loop_two_sum_scores_85_and_suggests_dict(self) -> None:
        code = (
            "def two_sum(nums, target):\n"
            "    for i in range(len(nums)):\n"
            "        for j in range(i + 1, len(nums)):\n"
            "            if nums[i] + nums[j] == target:\n"
            "                return [i, j]\n"
            "    return []\n"
        )
        report = evaluate_submission("two_sum", code)
        self.assertEqual(report.verdict, "Accepted")
        self.assertEqual(report.score, 85)
        self.assertEqual(report.ast_analysis.max_loop_depth, 2)
        self.assertEqual(report.ast_analysis.estimated_time_complexity, "O(n^2)")
        self.assertTrue(any("dict" in s for s in report.feedback["en"].next_steps))
        self.assertTrue(any("dict" in s or "dicionário" in s for s in report.feedback["pt-BR"].next_steps))

    def test_infinite_loop_enforces_strict_timeout_cleanly(self) -> None:
        infinite_code = (
            "def binary_search(nums, target):\n"
            "    while True:\n"
            "        pass\n"
        )
        start = time.perf_counter()
        report = evaluate_submission("binary_search", infinite_code, timeout_seconds=0.5)
        elapsed = time.perf_counter() - start

        self.assertEqual(report.verdict, "TimeLimitExceeded")
        self.assertLess(elapsed, 1.5, "Sandbox failed to kill infinite loop promptly!")
        assert report.sandbox_result is not None
        self.assertTrue(report.sandbox_result.timed_out)
        self.assertIn("Time Limit Exceeded", report.feedback["en"].headline)
        self.assertIn("Tempo Limite Excedido", report.feedback["pt-BR"].headline)

    def test_hidden_test_failure_never_leaks_secret_inputs_or_expected_values(self) -> None:
        # Passes positive public tests for two_sum, but fails negative numbers hidden test ([-5, 12, -3, 8], -8)
        code = (
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    if target <= 0:\n"
            "        return [99, 99]\n"
            "    seen = {}\n"
            "    for i, v in enumerate(nums):\n"
            "        if target - v in seen:\n"
            "            return [seen[target - v], i]\n"
            "        seen[v] = i\n"
            "    return []\n"
        )
        report = evaluate_submission("two_sum", code)
        self.assertEqual(report.verdict, "WrongAnswer")
        assert report.sandbox_result is not None

        hidden_outcomes = [o for o in report.sandbox_result.outcomes if o.is_hidden]
        self.assertTrue(any(not o.passed for o in hidden_outcomes))
        for ho in hidden_outcomes:
            self.assertEqual(ho.args_repr, "<hidden>")
            self.assertEqual(ho.expected_repr, "<hidden>")
            self.assertNotIn("-5, 12, -3", str(report.to_dict()))

    def test_runtime_exception_is_captured_gracefully(self) -> None:
        buggy_code = (
            "def is_palindrome(text: str) -> bool:\n"
            "    x = 1 / 0\n"
            "    return bool(x)\n"
        )
        report = evaluate_submission("is_palindrome", buggy_code)
        self.assertEqual(report.verdict, "RuntimeError")
        assert report.sandbox_result is not None
        self.assertTrue(any(o.error and "ZeroDivisionError" in o.error for o in report.sandbox_result.outcomes))

    def test_security_blocked_skips_sandbox_execution(self) -> None:
        malicious_code = (
            "import os\n"
            "def two_sum(nums, target):\n"
            "    os.remove('important.txt')\n"
            "    return [0, 1]\n"
        )
        report = evaluate_submission("two_sum", malicious_code)
        self.assertEqual(report.verdict, "SecurityBlocked")
        self.assertEqual(report.score, 0)
        self.assertIsNone(report.sandbox_result)
        self.assertIn("Security", report.feedback["en"].headline)
        self.assertIn("Segurança", report.feedback["pt-BR"].headline)


if __name__ == "__main__":
    unittest.main()
