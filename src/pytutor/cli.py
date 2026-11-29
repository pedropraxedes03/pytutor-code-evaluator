"""
Command-Line Interface for PyTutor Code Evaluator.

Usage examples:
  python -m pytutor.cli --demo
  python -m pytutor.cli --list-problems
  python -m pytutor.cli --problem two_sum --file submission.py --lang pt-BR
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import EvaluationReport, __version__, evaluate_submission, list_problems


def _configure_utf8_stdout() -> None:
    """Ensure UTF-8 output on Windows consoles so PT-BR accents & box characters render cleanly."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass


DEMO_SCENARIOS: list[tuple[str, str, str]] = [
    (
        "1. Optimal Hash-Map O(n)",
        "two_sum",
        (
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    seen: dict[int, int] = {}\n"
            "    for idx, val in enumerate(nums):\n"
            "        diff = target - val\n"
            "        if diff in seen:\n"
            "            return [seen[diff], idx]\n"
            "        seen[val] = idx\n"
            "    return []\n"
        ),
    ),
    (
        "2. Suboptimal Brute-Force O(n^2)",
        "two_sum",
        (
            "def two_sum(nums, target):\n"
            "    for i in range(len(nums)):\n"
            "        for j in range(i + 1, len(nums)):\n"
            "            if nums[i] + nums[j] == target:\n"
            "                return [i, j]\n"
            "    return []\n"
        ),
    ),
    (
        "3. Hidden Edge-Case Failure",
        "valid_parentheses",
        (
            "def valid_parentheses(s: str) -> bool:\n"
            "    stack = []\n"
            "    pairs = {')': '(', ']': '[', '}': '{'}\n"
            "    for ch in s:\n"
            "        if ch in pairs:\n"
            "            if not stack or stack.pop() != pairs[ch]:\n"
            "                return False\n"
            "        else:\n"
            "            stack.append(ch)\n"
            "    return True  # Bug: forgot to verify stack is empty!\n"
        ),
    ),
    (
        "4. Infinite Loop Timeout",
        "binary_search",
        (
            "def binary_search(nums: list[int], target: int) -> int:\n"
            "    left, right = 0, len(nums) - 1\n"
            "    while left <= right:\n"
            "        mid = (left + right) // 2\n"
            "        if nums[mid] == target:\n"
            "            return mid\n"
            "        # Bug: forgot to update left/right -> infinite loop!\n"
            "    return -1\n"
        ),
    ),
    (
        "5. Malicious Import Blocked",
        "two_sum",
        (
            "import os\n"
            "import subprocess\n\n"
            "def two_sum(nums, target):\n"
            "    os.system('whoami')\n"
            "    return [0, 1]\n"
        ),
    ),
]


def _print_report_detail(report: EvaluationReport, lang: str) -> None:
    fb = report.feedback[lang]
    ast_info = report.ast_analysis
    print(f"\n{'=' * 78}")
    print(f"  Problem : {report.problem_id}  |  Verdict: {report.verdict}  |  Score: {report.score}/100")
    print(
        f"  AST     : Cyclomatic={ast_info.cyclomatic_complexity}  |  LoopDepth={ast_info.max_loop_depth} "
        f"({ast_info.estimated_time_complexity})  |  TypeHints={ast_info.uses_type_hints}"
    )
    print(f"{'-' * 78}")
    print(f"  [{lang}] {fb.headline}")
    print(f"  {fb.summary}")
    print(f"  Complexity: {fb.complexity_feedback}")
    if fb.strengths:
        print("  Strengths:")
        for item in fb.strengths:
            print(f"    + {item}")
    if fb.next_steps:
        print("  Next Steps:")
        for item in fb.next_steps:
            print(f"    -> {item}")
    print(f"{'=' * 78}")


def run_demo() -> int:
    """Execute the 5 showcase grading scenarios and print a formatted comparison report."""
    print(f"\nPyTutor Code Evaluator v{__version__} — Live Grading & AST Analysis Demo")
    print("=" * 100)
    header = (
        f"{'Scenario':<33} | {'Problem':<17} | {'Verdict':<17} | "
        f"{'Score':>7} | {'Complexity':<10} | {'Time':>6}"
    )
    print(header)
    print("-" * 100)

    reports: list[tuple[str, EvaluationReport]] = []
    for label, problem_id, code in DEMO_SCENARIOS:
        report = evaluate_submission(problem_id=problem_id, code=code, timeout_seconds=0.8)
        reports.append((label, report))
        time_str = (
            f"{report.sandbox_result.execution_time_ms:.0f}ms"
            if report.sandbox_result is not None
            else "0ms*"
        )
        comp_str = (
            report.ast_analysis.estimated_time_complexity
            if report.ast_analysis.is_safe and report.ast_analysis.syntax_valid
            else "BLOCKED"
        )
        score_str = f"{report.score}/100"
        print(
            f"{label:<33} | {problem_id:<17} | {report.verdict:<17} | "
            f"{score_str:>7} | {comp_str:<10} | {time_str:>6}"
        )

    print("-" * 100)
    print("* 0ms indicates submission was intercepted statically by the AST Security/Syntax Gate before execution.\n")

    # Showcase bilingual feedback on Scenario 2 (EN) and Scenario 3 (PT-BR)
    suboptimal_report = reports[1][1]
    edge_case_report = reports[2][1]

    print("Sample Pedagogical Feedback Showcase (English — Suboptimal O(n^2) Detection):")
    _print_report_detail(suboptimal_report, "en")

    print("\nSample Pedagogical Feedback Showcase (Português PT-BR — Hidden Edge-Case Guidance):")
    _print_report_detail(edge_case_report, "pt-BR")
    return 0


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdout()
    parser = argparse.ArgumentParser(
        prog="pytutor",
        description="PyTutor Code Evaluator — AST Static Analyzer, Sandbox Grader & Bilingual Feedback Engine",
    )
    parser.add_argument("--demo", action="store_true", help="Run built-in grading showcase across 5 scenarios")
    parser.add_argument("--list-problems", action="store_true", help="List all built-in CS challenges")
    parser.add_argument("--problem", type=str, help="Problem ID to evaluate (e.g., two_sum)")
    parser.add_argument("--file", type=str, help="Path to Python submission file")
    parser.add_argument(
        "--lang",
        choices=["en", "pt-BR"],
        default="en",
        help="Feedback display language (default: en)",
    )
    parser.add_argument("--json", action="store_true", help="Emit full evaluation report as JSON")

    args = parser.parse_args(argv)

    if args.demo:
        return run_demo()

    if args.list_problems:
        problems = list_problems()
        if args.json:
            print(json.dumps(problems, indent=2, ensure_ascii=False))
        else:
            print(f"Available Challenges ({len(problems)}):")
            for p in problems:
                print(
                    f"  - {p['id']:<18} [{p['difficulty']:<11}] "
                    f"Target: {p['target_time_complexity']:<8} | {p['title'][args.lang]}"
                )
        return 0

    if args.problem and args.file:
        source_path = Path(args.file)
        if not source_path.is_file():
            print(f"Error: file not found: {source_path}", file=sys.stderr)
            return 2
        code = source_path.read_text(encoding="utf-8")
        report = evaluate_submission(problem_id=args.problem, code=code)
        if args.json:
            print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
        else:
            _print_report_detail(report, args.lang)
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
