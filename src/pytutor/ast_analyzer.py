"""
Static Python AST Analyzer & Security Policy Gate.

Inspects untrusted student code BEFORE execution to:
  1. Catch syntax errors with human-friendly line/column pointers.
  2. Enforce a strict AST security policy (blocking dangerous imports, calls, and dunders).
  3. Compute McCabe Cyclomatic Complexity per function.
  4. Measure maximum nested loop depth (e.g., flagging O(n^2) / O(n^3) nested loops).
  5. Detect Pythonic constructs: recursion, comprehensions, and type annotations.
"""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, field
from typing import Any

# Allowed pure-algorithm standard library modules for CS problems
ALLOWED_IMPORTS: frozenset[str] = frozenset(
    {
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
)

# Explicitly blocked dangerous modules (plus anything outside ALLOWED_IMPORTS)
HIGH_RISK_MODULES: frozenset[str] = frozenset(
    {
        "builtins",
        "ctypes",
        "http",
        "importlib",
        "inspect",
        "io",
        "marshal",
        "multiprocessing",
        "os",
        "pathlib",
        "pickle",
        "platform",
        "pty",
        "shutil",
        "signal",
        "socket",
        "ssl",
        "subprocess",
        "sys",
        "tempfile",
        "threading",
        "urllib",
        "webbrowser",
    }
)

# Blocked builtin calls that allow arbitrary code execution, file I/O, or introspection
BLOCKED_CALLS: frozenset[str] = frozenset(
    {
        "__import__",
        "breakpoint",
        "compile",
        "delattr",
        "eval",
        "exec",
        "getattr",
        "globals",
        "input",
        "locals",
        "memoryview",
        "open",
        "setattr",
        "vars",
    }
)

# Blocked dunder attributes often used in Python sandbox escape payloads
BLOCKED_ATTRIBUTES: frozenset[str] = frozenset(
    {
        "__bases__",
        "__builtins__",
        "__class__",
        "__closure__",
        "__code__",
        "__dict__",
        "__frame__",
        "__globals__",
        "__import__",
        "__loader__",
        "__mro__",
        "__spec__",
        "__subclasses__",
    }
)


@dataclass(slots=True)
class SyntaxIssue:
    message: str
    line: int
    column: int
    source_line: str
    pointer: str


@dataclass(slots=True)
class SecurityViolation:
    rule: str
    identifier: str
    message: str
    line: int
    column: int


@dataclass(slots=True)
class FunctionMetrics:
    name: str
    lineno: int
    cyclomatic_complexity: int
    max_loop_depth: int
    uses_recursion: bool
    uses_list_comprehension: bool
    uses_type_hints: bool


@dataclass(slots=True)
class ASTAnalysisResult:
    syntax_valid: bool
    is_safe: bool
    syntax_issue: SyntaxIssue | None = None
    security_violations: list[SecurityViolation] = field(default_factory=list)
    functions: list[FunctionMetrics] = field(default_factory=list)
    target_function_found: bool = False
    cyclomatic_complexity: int = 1
    max_loop_depth: int = 0
    estimated_time_complexity: str = "O(1)"
    uses_recursion: bool = False
    uses_list_comprehension: bool = False
    uses_type_hints: bool = False
    total_lines_of_code: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _compute_cyclomatic_complexity(node: ast.AST) -> int:
    """
    Compute McCabe Cyclomatic Complexity:
      M = 1 + number of decision points inside the AST subtree.
    """
    complexity = 1
    for child in ast.walk(node):
        if isinstance(
            child,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.ExceptHandler,
                ast.IfExp,
            ),
        ):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            # `a and b and c` adds 2 decision paths
            complexity += max(1, len(child.values) - 1)
        elif isinstance(child, ast.comprehension):
            # Each generator clause + each `if` filter adds a decision branch
            complexity += 1 + len(child.ifs)
        elif isinstance(child, ast.Match):
            complexity += max(0, len(child.cases) - 1)
    return complexity


def _compute_max_loop_depth(node: ast.AST, current_depth: int = 0) -> int:
    """
    Recursively compute the maximum nesting depth of loops (`for`, `while`, and
    comprehension generators) within a node without descending into nested `def`/`class`
    definitions unless evaluating module-level fallback.
    """
    max_depth = current_depth

    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and current_depth > 0:
            # Nested helper function starts from current loop context if called inside loop,
            # or inspected separately at function level.
            continue

        if isinstance(child, (ast.For, ast.AsyncFor, ast.While)):
            branch_depth = _compute_max_loop_depth(child, current_depth + 1)
            max_depth = max(max_depth, branch_depth)
        elif isinstance(child, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            comp_loops = len(child.generators)
            # Also inspect inside the element expression in case of nested comprehensions!
            inner_depth = current_depth + comp_loops
            for sub in ast.iter_child_nodes(child):
                if not isinstance(sub, ast.comprehension):
                    inner_depth = max(inner_depth, _compute_max_loop_depth(sub, current_depth + comp_loops))
            max_depth = max(max_depth, inner_depth)
        else:
            max_depth = max(max_depth, _compute_max_loop_depth(child, current_depth))

    return max_depth


def _detect_recursion(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Return True if `func_node` invokes its own identifier within its body."""
    target_name = func_node.name
    for stmt in func_node.body:
        for child in ast.walk(stmt):
            if isinstance(child, ast.Call):
                if isinstance(child.func, ast.Name) and child.func.id == target_name:
                    return True
    return False


def _detect_comprehensions(node: ast.AST) -> bool:
    """Return True if any comprehension expression appears in `node`."""
    for child in ast.walk(node):
        if isinstance(child, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            return True
    return False


def _detect_type_hints(node: ast.AST) -> bool:
    """Return True if parameter annotations, return annotations, or variable type hints exist."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        if node.returns is not None:
            return True
        all_args = (
            list(node.args.posonlyargs)
            + list(node.args.args)
            + list(node.args.kwonlyargs)
            + ([node.args.vararg] if node.args.vararg else [])
            + ([node.args.kwarg] if node.args.kwarg else [])
        )
        if any(arg.annotation is not None for arg in all_args):
            return True
    for child in ast.walk(node):
        if isinstance(child, ast.AnnAssign):
            return True
    return False


def _estimate_complexity_label(max_loop_depth: int, uses_recursion: bool) -> str:
    """Produce a heuristic Big-O complexity label from static structure."""
    if uses_recursion and max_loop_depth == 0:
        return "O(n) / Recursive"
    if uses_recursion and max_loop_depth >= 1:
        return "O(n * Recursive)"
    if max_loop_depth == 0:
        return "O(1)"
    if max_loop_depth == 1:
        return "O(n)"
    if max_loop_depth == 2:
        return "O(n^2)"
    return f"O(n^{max_loop_depth})"


def _scan_security_violations(tree: ast.AST) -> list[SecurityViolation]:
    """Inspect the full AST for prohibited imports, builtin calls, or dunder access."""
    violations: list[SecurityViolation] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in HIGH_RISK_MODULES or root_mod not in ALLOWED_IMPORTS:
                    violations.append(
                        SecurityViolation(
                            rule="BLOCKED_IMPORT",
                            identifier=alias.name,
                            message=(
                                f"Import of module '{alias.name}' is blocked by the sandbox security policy. "
                                f"Allowed modules: {', '.join(sorted(ALLOWED_IMPORTS))}."
                            ),
                            line=getattr(node, "lineno", 1),
                            column=getattr(node, "col_offset", 0) + 1,
                        )
                    )

        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                violations.append(
                    SecurityViolation(
                        rule="BLOCKED_RELATIVE_IMPORT",
                        identifier=node.module or ".",
                        message="Relative imports are prohibited inside student submissions.",
                        line=getattr(node, "lineno", 1),
                        column=getattr(node, "col_offset", 0) + 1,
                    )
                )
            else:
                root_mod = (node.module or "").split(".")[0]
                if root_mod in HIGH_RISK_MODULES or root_mod not in ALLOWED_IMPORTS:
                    violations.append(
                        SecurityViolation(
                            rule="BLOCKED_IMPORT",
                            identifier=node.module or "<unknown>",
                            message=(
                                f"Import from '{node.module}' is blocked by the sandbox security policy. "
                                f"Allowed modules: {', '.join(sorted(ALLOWED_IMPORTS))}."
                            ),
                            line=getattr(node, "lineno", 1),
                            column=getattr(node, "col_offset", 0) + 1,
                        )
                    )

        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in BLOCKED_CALLS:
                violations.append(
                    SecurityViolation(
                        rule="BLOCKED_BUILTIN_CALL",
                        identifier=node.func.id,
                        message=f"Call to restricted builtin '{node.func.id}()' is prohibited.",
                        line=getattr(node, "lineno", 1),
                        column=getattr(node, "col_offset", 0) + 1,
                    )
                )

        elif isinstance(node, ast.Attribute):
            if node.attr in BLOCKED_ATTRIBUTES:
                violations.append(
                    SecurityViolation(
                        rule="BLOCKED_DUNDER_ACCESS",
                        identifier=node.attr,
                        message=f"Access to restricted internal attribute '{node.attr}' is prohibited.",
                        line=getattr(node, "lineno", 1),
                        column=getattr(node, "col_offset", 0) + 1,
                    )
                )

        elif isinstance(node, ast.Name):
            if node.id in {"__builtins__", "__loader__", "__spec__"}:
                violations.append(
                    SecurityViolation(
                        rule="BLOCKED_IDENTIFIER",
                        identifier=node.id,
                        message=f"Reference to internal identifier '{node.id}' is prohibited.",
                        line=getattr(node, "lineno", 1),
                        column=getattr(node, "col_offset", 0) + 1,
                    )
                )

    return violations


def analyze_code(code: str, target_function: str | None = None) -> ASTAnalysisResult:
    """
    Parse and statically inspect `code` without executing it.

    Returns syntax diagnostics, security gate results, per-function metrics,
    cyclomatic complexity, nested loop depth, and Pythonic feature flags.
    """
    non_empty_lines = [
        ln for ln in code.splitlines() if ln.strip() and not ln.strip().startswith("#")
    ]
    loc = len(non_empty_lines)

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        line_no = exc.lineno or 1
        col_no = exc.offset or 1
        raw_line = (exc.text or "").rstrip("\r\n")
        caret_pos = max(0, col_no - 1)
        pointer = (" " * caret_pos) + "^"
        issue = SyntaxIssue(
            message=exc.msg,
            line=line_no,
            column=col_no,
            source_line=raw_line,
            pointer=pointer,
        )
        return ASTAnalysisResult(
            syntax_valid=False,
            is_safe=False,
            syntax_issue=issue,
            total_lines_of_code=loc,
        )

    violations = _scan_security_violations(tree)
    func_metrics: list[FunctionMetrics] = []

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            cc = _compute_cyclomatic_complexity(node)
            loop_depth = _compute_max_loop_depth(node)
            rec = _detect_recursion(node)
            comp = _detect_comprehensions(node)
            hints = _detect_type_hints(node)
            func_metrics.append(
                FunctionMetrics(
                    name=node.name,
                    lineno=node.lineno,
                    cyclomatic_complexity=cc,
                    max_loop_depth=loop_depth,
                    uses_recursion=rec,
                    uses_list_comprehension=comp,
                    uses_type_hints=hints,
                )
            )

    selected_metric: FunctionMetrics | None = None
    target_found = False
    if target_function:
        for fm in func_metrics:
            if fm.name == target_function:
                selected_metric = fm
                target_found = True
                break
    elif func_metrics:
        selected_metric = func_metrics[0]
        target_found = True

    if selected_metric is not None:
        # Aggregate helper functions if defined in the same submission
        max_cc = max(fm.cyclomatic_complexity for fm in func_metrics)
        max_loops = max(fm.max_loop_depth for fm in func_metrics)
        uses_rec = any(fm.uses_recursion for fm in func_metrics)
        uses_comp = any(fm.uses_list_comprehension for fm in func_metrics) or _detect_comprehensions(tree)
        uses_hints = selected_metric.uses_type_hints or any(fm.uses_type_hints for fm in func_metrics)
    else:
        max_cc = _compute_cyclomatic_complexity(tree)
        max_loops = _compute_max_loop_depth(tree)
        uses_rec = False
        uses_comp = _detect_comprehensions(tree)
        uses_hints = _detect_type_hints(tree)

    estimated_complexity = _estimate_complexity_label(max_loops, uses_rec)

    return ASTAnalysisResult(
        syntax_valid=True,
        is_safe=len(violations) == 0,
        syntax_issue=None,
        security_violations=violations,
        functions=func_metrics,
        target_function_found=target_found,
        cyclomatic_complexity=max_cc,
        max_loop_depth=max_loops,
        estimated_time_complexity=estimated_complexity,
        uses_recursion=uses_rec,
        uses_list_comprehension=uses_comp,
        uses_type_hints=uses_hints,
        total_lines_of_code=loc,
    )
