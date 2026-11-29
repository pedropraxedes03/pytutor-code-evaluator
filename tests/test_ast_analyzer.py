from __future__ import annotations

import unittest

from pytutor.ast_analyzer import analyze_code


class TestASTAnalyzer(unittest.TestCase):
    def test_syntax_error_reports_line_and_pointer(self) -> None:
        bad_code = "def two_sum(nums, target)\n    return []\n"
        res = analyze_code(bad_code, target_function="two_sum")
        self.assertFalse(res.syntax_valid)
        self.assertFalse(res.is_safe)
        self.assertIsNotNone(res.syntax_issue)
        assert res.syntax_issue is not None
        self.assertEqual(res.syntax_issue.line, 1)
        self.assertIn("^", res.syntax_issue.pointer)

    def test_blocks_dangerous_imports(self) -> None:
        for mod_stmt in [
            "import os\ndef f(): return 1",
            "from subprocess import Popen\ndef f(): return 1",
            "import socket, sys\ndef f(): return 1",
        ]:
            with self.subTest(stmt=mod_stmt):
                res = analyze_code(mod_stmt, target_function="f")
                self.assertTrue(res.syntax_valid)
                self.assertFalse(res.is_safe)
                self.assertGreaterEqual(len(res.security_violations), 1)
                self.assertEqual(res.security_violations[0].rule, "BLOCKED_IMPORT")

    def test_blocks_dangerous_builtin_calls(self) -> None:
        for bad_call in [
            "def f(x):\n    return eval(x)",
            "def f(x):\n    exec('a=1')\n    return 0",
            "def f(x):\n    return open('/etc/passwd').read()",
            "def f(x):\n    return __import__('os')",
        ]:
            with self.subTest(code=bad_call):
                res = analyze_code(bad_call, target_function="f")
                self.assertTrue(res.syntax_valid)
                self.assertFalse(res.is_safe)
                self.assertTrue(
                    any(v.rule == "BLOCKED_BUILTIN_CALL" for v in res.security_violations)
                )

    def test_blocks_dunder_sandbox_escape_attributes(self) -> None:
        escape_code = "def f():\n    return ().__class__.__subclasses__()\n"
        res = analyze_code(escape_code, target_function="f")
        self.assertFalse(res.is_safe)
        self.assertTrue(any(v.rule == "BLOCKED_DUNDER_ACCESS" for v in res.security_violations))

    def test_allows_safe_algorithm_imports(self) -> None:
        safe_code = (
            "import bisect\n"
            "import heapq\n"
            "import math\n"
            "from collections import Counter, deque\n"
            "from typing import List\n\n"
            "def solve(items: List[int]) -> int:\n"
            "    counts = Counter(items)\n"
            "    return len(counts)\n"
        )
        res = analyze_code(safe_code, target_function="solve")
        self.assertTrue(res.syntax_valid)
        self.assertTrue(res.is_safe)
        self.assertEqual(len(res.security_violations), 0)

    def test_nested_loop_depth_and_big_o_estimation(self) -> None:
        const_code = "def f(n: int) -> int:\n    return n * (n + 1) // 2\n"
        linear_code = "def f(nums):\n    s = 0\n    for x in nums:\n        s += x\n    return s\n"
        quad_code = (
            "def f(nums):\n"
            "    c = 0\n"
            "    for x in nums:\n"
            "        for y in nums:\n"
            "            c += x * y\n"
            "    return c\n"
        )
        cubic_code = (
            "def f(nums):\n"
            "    c = 0\n"
            "    for x in nums:\n"
            "        for y in nums:\n"
            "            for z in nums:\n"
            "                c += x + y + z\n"
            "    return c\n"
        )

        r0 = analyze_code(const_code, "f")
        r1 = analyze_code(linear_code, "f")
        r2 = analyze_code(quad_code, "f")
        r3 = analyze_code(cubic_code, "f")

        self.assertEqual((r0.max_loop_depth, r0.estimated_time_complexity), (0, "O(1)"))
        self.assertEqual((r1.max_loop_depth, r1.estimated_time_complexity), (1, "O(n)"))
        self.assertEqual((r2.max_loop_depth, r2.estimated_time_complexity), (2, "O(n^2)"))
        self.assertEqual((r3.max_loop_depth, r3.estimated_time_complexity), (3, "O(n^3)"))

    def test_cyclomatic_complexity_calculation(self) -> None:
        branchy_code = (
            "def classify(x: int, y: int) -> str:\n"
            "    if x > 0 and y > 0:\n"
            "        return 'Q1'\n"
            "    elif x < 0:\n"
            "        return 'left'\n"
            "    for i in range(3):\n"
            "        if i == x:\n"
            "            return 'match'\n"
            "    return 'other'\n"
        )
        res = analyze_code(branchy_code, "classify")
        # 1 base + if(1) + BoolOp 'and'(1) + elif(1) + for(1) + inner if(1) = 6
        self.assertEqual(res.cyclomatic_complexity, 6)

    def test_detects_recursion_comprehensions_and_type_hints(self) -> None:
        rec_code = (
            "def fact(n: int) -> int:\n"
            "    squares = [k * k for k in range(2)]\n"
            "    if n <= 1:\n"
            "        return squares[1]\n"
            "    return n * fact(n - 1)\n"
        )
        res = analyze_code(rec_code, "fact")
        self.assertTrue(res.uses_recursion)
        self.assertTrue(res.uses_list_comprehension)
        self.assertTrue(res.uses_type_hints)


if __name__ == "__main__":
    unittest.main()
