"""
PyTutor Code Evaluator — AST Static Complexity Analyzer, Isolated Sandbox Runner,
and Bilingual Pedagogical Feedback Engine (PT-BR & EN).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .ast_analyzer import ASTAnalysisResult, analyze_code
from .feedback_engine import PedagogicalFeedback, build_feedback
from .problem_bank import PROBLEMS, ProblemSpec, TestCase, get_problem, list_problems
from .sandbox_runner import SandboxResult, TestCaseOutcome, run_in_sandbox

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "ASTAnalysisResult",
    "EvaluationReport",
    "PROBLEMS",
    "PedagogicalFeedback",
    "ProblemSpec",
    "SandboxResult",
    "TestCase",
    "TestCaseOutcome",
    "analyze_code",
    "build_feedback",
    "evaluate_submission",
    "get_problem",
    "list_problems",
    "run_in_sandbox",
]


@dataclass(slots=True)
class EvaluationReport:
    """Complete end-to-end grading report combining static AST & dynamic sandbox results."""

    problem_id: str
    verdict: str
    score: int
    ast_analysis: ASTAnalysisResult
    sandbox_result: SandboxResult | None
    feedback: dict[str, PedagogicalFeedback] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "problem_id": self.problem_id,
            "verdict": self.verdict,
            "score": self.score,
            "ast_analysis": self.ast_analysis.to_dict(),
            "sandbox_result": self.sandbox_result.to_dict() if self.sandbox_result else None,
            "feedback": {lang: asdict(fb) for lang, fb in self.feedback.items()},
        }


def evaluate_submission(
    problem_id: str,
    code: str,
    timeout_seconds: float = 1.2,
) -> EvaluationReport:
    """
    Full grading pipeline:
      1. Look up problem specification from the problem bank.
      2. Run static AST security & complexity analysis BEFORE executing any code.
      3. Execute in an isolated subprocess sandbox only if syntax & security gates pass.
      4. Synthesize bilingual (EN + PT-BR) pedagogical feedback and compute final score.
    """
    problem = get_problem(problem_id)
    ast_result = analyze_code(code, target_function=problem.function_name)

    if not ast_result.syntax_valid:
        sandbox_res = None
        verdict = "SyntaxError"
    elif not ast_result.is_safe:
        sandbox_res = None
        verdict = "SecurityBlocked"
    else:
        sandbox_res = run_in_sandbox(
            code=code,
            function_name=problem.function_name,
            test_cases=problem.test_cases,
            timeout_seconds=timeout_seconds,
        )
        verdict = sandbox_res.verdict

    score, feedback_map = build_feedback(
        problem=problem,
        ast_result=ast_result,
        sandbox_result=sandbox_res,
        verdict=verdict,
    )

    return EvaluationReport(
        problem_id=problem.id,
        verdict=verdict,
        score=score,
        ast_analysis=ast_result,
        sandbox_result=sandbox_res,
        feedback=feedback_map,
    )
