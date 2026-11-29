"""
Isolated Subprocess Sandbox Runner for Untrusted Student Code.

Executes student functions against public and hidden test cases inside an
isolated Python child process (`-I -B`) with:
  - Restricted `__builtins__` and safe module import allowlist
  - Strict wall-clock timeout enforcement (`TimeLimitExceeded` on infinite loops)
  - Per-test execution timing and peak memory measurement (`tracemalloc`)
  - Clean stdout capture without polluting the grader's streams
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .problem_bank import TestCase

# Self-contained worker executed in an isolated Python child process (`python -I -B -c ...`)
_ISOLATED_WORKER_SCRIPT = r"""
import builtins
import copy
import io
import json
import sys
import time
import traceback
import tracemalloc
from contextlib import redirect_stdout

ALLOWED_MODULES = {
    "bisect",
    "collections",
    "functools",
    "heapq",
    "itertools",
    "math",
    "operator",
    "re",
    "string",
    "typing",
}

REAL_IMPORT = builtins.__import__

def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    root = name.split(".")[0]
    if level != 0 or root not in ALLOWED_MODULES:
        raise ImportError(f"Import of '{name}' is blocked by sandbox policy.")
    return REAL_IMPORT(name, globals, locals, fromlist, level)

SAFE_BUILTINS_NAMES = [
    "abs", "all", "any", "ascii", "bin", "bool", "bytearray", "bytes",
    "callable", "chr", "classmethod", "complex", "dict", "divmod",
    "enumerate", "filter", "float", "format", "frozenset", "hash", "hex",
    "id", "int", "isinstance", "issubclass", "iter", "len", "list", "map",
    "max", "min", "next", "object", "oct", "ord", "pow", "print", "property",
    "range", "repr", "reversed", "round", "set", "slice", "sorted",
    "staticmethod", "str", "sum", "super", "tuple", "type", "zip",
    "ArithmeticError", "AssertionError", "AttributeError", "Exception",
    "IndexError", "KeyError", "LookupError", "MemoryError", "NameError",
    "NotImplementedError", "OverflowError", "RecursionError", "RuntimeError",
    "StopIteration", "TypeError", "UnboundLocalError", "ValueError",
    "ZeroDivisionError", "True", "False", "None",
]

safe_builtins = {k: getattr(builtins, k) for k in SAFE_BUILTINS_NAMES if hasattr(builtins, k)}
safe_builtins["__import__"] = safe_import

def main():
    raw = sys.stdin.read()
    payload = json.loads(raw)
    code = payload["code"]
    fn_name = payload["function_name"]
    test_cases = payload["test_cases"]

    namespace = {"__builtins__": safe_builtins, "__name__": "__student__"}
    module_stdout = io.StringIO()

    tracemalloc.start()
    try:
        with redirect_stdout(module_stdout):
            compiled = compile(code, "<student_submission>", "exec")
            exec(compiled, namespace, namespace)
    except Exception as exc:
        tracemalloc.stop()
        print(json.dumps({
            "status": "RuntimeError",
            "error_message": f"{type(exc).__name__}: {exc}",
            "captured_stdout": module_stdout.getvalue()[:1000],
            "outcomes": [],
            "peak_memory_kb": 0.0,
        }))
        return

    target_fn = namespace.get(fn_name)
    if not callable(target_fn):
        tracemalloc.stop()
        print(json.dumps({
            "status": "RuntimeError",
            "error_message": f"Expected callable function '{fn_name}' was not defined.",
            "captured_stdout": module_stdout.getvalue()[:1000],
            "outcomes": [],
            "peak_memory_kb": 0.0,
        }))
        return

    outcomes = []
    all_passed = True
    had_runtime_error = False

    for idx, tc in enumerate(test_cases):
        args_copy = copy.deepcopy(tc["args"])
        kwargs_copy = copy.deepcopy(tc.get("kwargs", {}))
        expected = tc["expected"]
        case_stdout = io.StringIO()
        t0 = time.perf_counter_ns()
        try:
            with redirect_stdout(case_stdout):
                actual = target_fn(*args_copy, **kwargs_copy)
            elapsed_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
            passed = (actual == expected)
            if not passed:
                all_passed = False
            outcomes.append({
                "index": idx,
                "description": tc["description"],
                "is_hidden": tc["is_hidden"],
                "passed": passed,
                "args_repr": repr(tc["args"]) if not tc["is_hidden"] else "<hidden>",
                "expected_repr": repr(expected) if not tc["is_hidden"] else "<hidden>",
                "actual_repr": repr(actual) if not tc["is_hidden"] else ("<matched>" if passed else "<mismatch>"),
                "error": None,
                "stdout": case_stdout.getvalue()[:500] if not tc["is_hidden"] else "",
                "elapsed_ms": round(elapsed_ms, 3),
            })
        except Exception as exc:
            elapsed_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
            all_passed = False
            had_runtime_error = True
            outcomes.append({
                "index": idx,
                "description": tc["description"],
                "is_hidden": tc["is_hidden"],
                "passed": False,
                "args_repr": repr(tc["args"]) if not tc["is_hidden"] else "<hidden>",
                "expected_repr": repr(expected) if not tc["is_hidden"] else "<hidden>",
                "actual_repr": None,
                "error": f"{type(exc).__name__}: {exc}",
                "stdout": case_stdout.getvalue()[:500] if not tc["is_hidden"] else "",
                "elapsed_ms": round(elapsed_ms, 3),
            })

    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    if all_passed:
        verdict = "Accepted"
    elif had_runtime_error:
        verdict = "RuntimeError"
    else:
        verdict = "WrongAnswer"

    print(json.dumps({
        "status": verdict,
        "error_message": None,
        "captured_stdout": module_stdout.getvalue()[:1000],
        "outcomes": outcomes,
        "peak_memory_kb": round(peak_bytes / 1024.0, 2),
    }))

if __name__ == "__main__":
    main()
"""


@dataclass(slots=True)
class TestCaseOutcome:
    index: int
    description: str
    is_hidden: bool
    passed: bool
    args_repr: str
    expected_repr: str
    actual_repr: str | None
    error: str | None
    stdout: str
    elapsed_ms: float


@dataclass(slots=True)
class SandboxResult:
    verdict: str
    passed_count: int
    total_count: int
    public_passed: int
    public_total: int
    hidden_passed: int
    hidden_total: int
    execution_time_ms: float
    peak_memory_kb: float
    timed_out: bool = False
    error_message: str | None = None
    captured_stdout: str = ""
    outcomes: list[TestCaseOutcome] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def run_in_sandbox(
    code: str,
    function_name: str,
    test_cases: list[TestCase],
    timeout_seconds: float = 1.2,
) -> SandboxResult:
    """
    Execute `function_name` from `code` against `test_cases` inside an isolated
    subprocess with a hard wall-clock timeout.
    """
    serialized_cases = [
        {
            "args": copy.deepcopy(tc.args),
            "kwargs": copy.deepcopy(tc.kwargs),
            "expected": copy.deepcopy(tc.expected),
            "description": tc.description,
            "is_hidden": tc.is_hidden,
        }
        for tc in test_cases
    ]
    payload = json.dumps(
        {
            "code": code,
            "function_name": function_name,
            "test_cases": serialized_cases,
        }
    )

    public_total = sum(1 for tc in test_cases if not tc.is_hidden)
    hidden_total = sum(1 for tc in test_cases if tc.is_hidden)
    total_count = len(test_cases)

    wall_start = time.perf_counter()
    try:
        completed = subprocess.run(
            [sys.executable, "-I", "-B", "-c", _ISOLATED_WORKER_SCRIPT],
            input=payload,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        wall_ms = round((time.perf_counter() - wall_start) * 1000.0, 2)
    except subprocess.TimeoutExpired:
        wall_ms = round((time.perf_counter() - wall_start) * 1000.0, 2)
        return SandboxResult(
            verdict="TimeLimitExceeded",
            passed_count=0,
            total_count=total_count,
            public_passed=0,
            public_total=public_total,
            hidden_passed=0,
            hidden_total=hidden_total,
            execution_time_ms=wall_ms,
            peak_memory_kb=0.0,
            timed_out=True,
            error_message=(
                f"Execution exceeded the strict time limit of {timeout_seconds:.2f}s "
                "(possible infinite loop or exponential blowup)."
            ),
            outcomes=[],
        )

    raw_stdout = (completed.stdout or "").strip()
    if completed.returncode != 0 or not raw_stdout:
        stderr_snippet = (completed.stderr or "Subprocess crashed unexpectedly.").strip()[:500]
        return SandboxResult(
            verdict="RuntimeError",
            passed_count=0,
            total_count=total_count,
            public_passed=0,
            public_total=public_total,
            hidden_passed=0,
            hidden_total=hidden_total,
            execution_time_ms=wall_ms,
            peak_memory_kb=0.0,
            timed_out=False,
            error_message=stderr_snippet,
            outcomes=[],
        )

    # Parse last JSON line emitted by the isolated worker
    last_line = raw_stdout.splitlines()[-1]
    data = json.loads(last_line)

    outcomes = [TestCaseOutcome(**item) for item in data.get("outcomes", [])]
    passed_count = sum(1 for o in outcomes if o.passed)
    public_passed = sum(1 for o in outcomes if not o.is_hidden and o.passed)
    hidden_passed = sum(1 for o in outcomes if o.is_hidden and o.passed)

    return SandboxResult(
        verdict=data["status"],
        passed_count=passed_count,
        total_count=total_count,
        public_passed=public_passed,
        public_total=public_total,
        hidden_passed=hidden_passed,
        hidden_total=hidden_total,
        execution_time_ms=wall_ms,
        peak_memory_kb=float(data.get("peak_memory_kb", 0.0)),
        timed_out=False,
        error_message=data.get("error_message"),
        captured_stdout=data.get("captured_stdout", ""),
        outcomes=outcomes,
    )
