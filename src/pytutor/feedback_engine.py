"""
Bilingual Pedagogical Feedback Engine (`en` & `pt-BR`).

Combines static AST metrics (cyclomatic complexity, nested loop depth, security
violations, Pythonic constructs) with dynamic sandbox test outcomes to produce
empathetic, instructor-grade feedback without leaking hidden test answers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .ast_analyzer import ASTAnalysisResult
    from .problem_bank import ProblemSpec
    from .sandbox_runner import SandboxResult


@dataclass(slots=True)
class PedagogicalFeedback:
    language: str
    headline: str
    summary: str
    complexity_feedback: str
    strengths: list[str] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)


def build_feedback(
    problem: ProblemSpec,
    ast_result: ASTAnalysisResult,
    sandbox_result: SandboxResult | None,
    verdict: str,
) -> tuple[int, dict[str, PedagogicalFeedback]]:
    """
    Calculate numeric grade (0-100) and generate structured pedagogical feedback
    in both English (`en`) and Brazilian Portuguese (`pt-BR`).
    """
    # 1. Syntax Error Gate
    if verdict == "SyntaxError" and ast_result.syntax_issue is not None:
        issue = ast_result.syntax_issue
        en = PedagogicalFeedback(
            language="en",
            headline="Syntax Error Detected Before Execution",
            summary=(
                f"Python could not parse your code on line {issue.line}, column {issue.column}: "
                f"{issue.message}."
            ),
            complexity_feedback="Static complexity analysis requires syntactically valid Python code.",
            strengths=[],
            next_steps=[
                f"Check line {issue.line}: `{issue.source_line.strip()}`",
                "Verify matching parentheses, colons (`:`) after `def`/`if`/`for`/`while`, and consistent indentation.",
            ],
        )
        pt = PedagogicalFeedback(
            language="pt-BR",
            headline="Erro de Sintaxe Detectado Antes da Execução",
            summary=(
                f"O interpretador Python não conseguiu analisar seu código na linha {issue.line}, "
                f"coluna {issue.column}: {issue.message}."
            ),
            complexity_feedback="A análise estática de complexidade requer um código Python sintaticamente válido.",
            strengths=[],
            next_steps=[
                f"Revise a linha {issue.line}: `{issue.source_line.strip()}`",
                "Verifique parênteses abertos, dois-pontos (`:`) após `def`/`if`/`for`/`while` e a indentação.",
            ],
        )
        return 0, {"en": en, "pt-BR": pt}

    # 2. Security Policy Gate
    if verdict == "SecurityBlocked":
        first_v = ast_result.security_violations[0]
        blocked_names = ", ".join(sorted({v.identifier for v in ast_result.security_violations}))
        en = PedagogicalFeedback(
            language="en",
            headline="Submission Blocked by AST Security Policy",
            summary=(
                f"Restricted operation `{first_v.identifier}` detected on line {first_v.line} "
                f"({first_v.rule}). Untrusted code was halted before execution."
            ),
            complexity_feedback="Execution skipped due to sandbox security policy violation.",
            strengths=["Syntax structure is valid."],
            next_steps=[
                f"Remove restricted imports/calls ({blocked_names}).",
                "Solve the challenge using pure Python data structures (`dict`, `set`, `list`) or safe algorithm modules (`math`, `collections`, `heapq`, `bisect`).",
            ],
        )
        pt = PedagogicalFeedback(
            language="pt-BR",
            headline="Submissão Bloqueada pela Política de Segurança AST",
            summary=(
                f"Operação restrita `{first_v.identifier}` detectada na linha {first_v.line} "
                f"({first_v.rule}). O código foi interrompido antes da execução no sandbox."
            ),
            complexity_feedback="Execução cancelada por violação da política de segurança.",
            strengths=["A sintaxe do código é válida."],
            next_steps=[
                f"Remova importações ou chamadas bloqueadas ({blocked_names}).",
                "Resolva o desafio usando estruturas nativas (`dict`, `set`, `list`) ou módulos algorítmicos seguros (`math`, `collections`, `heapq`, `bisect`).",
            ],
        )
        return 0, {"en": en, "pt-BR": pt}

    assert sandbox_result is not None

    # Gather static style & structure strengths
    strengths_en: list[str] = []
    strengths_pt: list[str] = []
    steps_en: list[str] = []
    steps_pt: list[str] = []

    if ast_result.uses_type_hints:
        strengths_en.append("Great software engineering practice: your function includes Python type hints.")
        strengths_pt.append("Excelente prática de engenharia de software: sua função utiliza type hints do Python.")

    if ast_result.uses_list_comprehension:
        strengths_en.append("Nice idiomatic Python: clean use of comprehension expressions.")
        strengths_pt.append("Ótimo Python idiomático: uso limpo de compreensões (comprehensions).")

    if ast_result.cyclomatic_complexity <= 6:
        strengths_en.append(
            f"Low McCabe cyclomatic complexity ({ast_result.cyclomatic_complexity}), keeping control flow easy to test and maintain."
        )
        strengths_pt.append(
            f"Baixa complexidade ciclomática de McCabe ({ast_result.cyclomatic_complexity}), mantendo o fluxo de controle legível e fácil de testar."
        )
    elif ast_result.cyclomatic_complexity >= 10:
        steps_en.append(
            f"High cyclomatic complexity ({ast_result.cyclomatic_complexity}): consider extracting helper functions or simplifying nested `if/elif` branches."
        )
        steps_pt.append(
            f"Complexidade ciclomática elevada ({ast_result.cyclomatic_complexity}): considere extrair funções auxiliares ou simplificar ramificações `if/elif`."
        )

    # 3. Time Limit Exceeded
    if verdict == "TimeLimitExceeded":
        if ast_result.max_loop_depth > problem.max_optimal_loop_depth:
            comp_en = (
                f"Detected nested loop depth {ast_result.max_loop_depth} ({ast_result.estimated_time_complexity}), "
                f"whereas the target time complexity is {problem.target_time_complexity}."
            )
            comp_pt = (
                f"Profundidade de laços aninhados detectada: {ast_result.max_loop_depth} ({ast_result.estimated_time_complexity}), "
                f"enquanto a complexidade esperada é {problem.target_time_complexity}."
            )
        else:
            comp_en = (
                f"Loop depth is {ast_result.max_loop_depth}, suggesting a loop termination bug (e.g., pointer/index never advancing) or unmemoized exponential recursion."
            )
            comp_pt = (
                f"A profundidade de laços é {ast_result.max_loop_depth}, indicando uma condição de parada que nunca é atingida (loop infinito) ou recursão exponencial sem memoização."
            )

        steps_en.insert(
            0,
            "Verify every `while` loop updates its loop variables (such as `left`/`right` pointers or counters) on every branch.",
        )
        steps_en.append(problem.optimization_hint_en)
        steps_pt.insert(
            0,
            "Verifique se todo laço `while` atualiza suas variáveis de controle (como ponteiros `left`/`right` ou contadores) em todos os caminhos.",
        )
        steps_pt.append(problem.optimization_hint_pt)

        en = PedagogicalFeedback(
            language="en",
            headline="Time Limit Exceeded (Infinite Loop or Asymptotic Bottleneck)",
            summary=sandbox_result.error_message or "Your code exceeded the execution timeout.",
            complexity_feedback=comp_en,
            strengths=strengths_en,
            next_steps=steps_en,
        )
        pt = PedagogicalFeedback(
            language="pt-BR",
            headline="Tempo Limite Excedido (Loop Infinito ou Gargalo Assintótico)",
            summary=(
                f"A execução ultrapassou o tempo limite de {sandbox_result.execution_time_ms:.0f}ms no sandbox isolado."
            ),
            complexity_feedback=comp_pt,
            strengths=strengths_pt,
            next_steps=steps_pt,
        )
        return 10, {"en": en, "pt-BR": pt}

    # Check complexity optimality
    suboptimal_loops = ast_result.max_loop_depth > problem.max_optimal_loop_depth
    unmemoized_recursion_warning = (
        problem.discourage_naive_recursion and ast_result.uses_recursion and ast_result.max_loop_depth == 0
    )
    is_optimal = not suboptimal_loops and not unmemoized_recursion_warning

    if suboptimal_loops:
        comp_en = (
            f"AST detected nested loops of depth {ast_result.max_loop_depth} (~{ast_result.estimated_time_complexity}), "
            f"exceeding the optimal {problem.target_time_complexity} target."
        )
        comp_pt = (
            f"A análise AST detectou laços aninhados de profundidade {ast_result.max_loop_depth} (~{ast_result.estimated_time_complexity}), "
            f"acima da meta ótima de {problem.target_time_complexity}."
        )
        steps_en.append(problem.optimization_hint_en)
        steps_pt.append(problem.optimization_hint_pt)
    elif unmemoized_recursion_warning:
        comp_en = (
            f"Recursive calls detected without iterative tabulation; watch out for exponential O(2^n) call trees when {problem.target_time_complexity} DP is expected."
        )
        comp_pt = (
            f"Recursão detectada: cuidado com árvores de chamadas exponenciais O(2^n) quando programação dinâmica {problem.target_time_complexity} é esperada."
        )
        steps_en.append(problem.optimization_hint_en)
        steps_pt.append(problem.optimization_hint_pt)
    else:
        comp_en = (
            f"Optimal structural complexity! Loop nesting depth is {ast_result.max_loop_depth} "
            f"({ast_result.estimated_time_complexity}), matching the {problem.target_time_complexity} target."
        )
        comp_pt = (
            f"Complexidade estrutural ótima! Profundidade de laços igual a {ast_result.max_loop_depth} "
            f"({ast_result.estimated_time_complexity}), alinhada à meta {problem.target_time_complexity}."
        )

    # 4. Accepted (100% tests passed)
    if verdict == "Accepted":
        strengths_en.insert(
            0,
            f"Passed all {sandbox_result.total_count}/{sandbox_result.total_count} test cases "
            f"({sandbox_result.public_total} public + {sandbox_result.hidden_total} hidden edge cases) "
            f"in {sandbox_result.execution_time_ms:.1f}ms.",
        )
        strengths_pt.insert(
            0,
            f"Aprovado em todos os {sandbox_result.total_count}/{sandbox_result.total_count} casos de teste "
            f"({sandbox_result.public_total} públicos + {sandbox_result.hidden_total} ocultos de borda) "
            f"em {sandbox_result.execution_time_ms:.1f}ms.",
        )

        if is_optimal:
            score = 100
            strengths_en.insert(1, f"Achieved optimal {problem.target_time_complexity} algorithmic structure.")
            strengths_pt.insert(1, f"Atingiu a estrutura algorítmica ótima de {problem.target_time_complexity}.")
            headline_en = f"Accepted — Optimal {problem.target_time_complexity} Solution (100/100)"
            headline_pt = f"Aceito — Solução Ótima {problem.target_time_complexity} (100/100)"
            summary_en = (
                "Outstanding work! Your solution is functionally rock-solid across all edge cases and meets the optimal complexity target."
            )
            summary_pt = (
                "Excelente trabalho! Sua solução passou em todos os casos de borda e atingiu a complexidade assintótica ideal."
            )
            if not steps_en:
                steps_en.append("Challenge mastered! Try solving with an alternative paradigm or reviewing space trade-offs.")
                steps_pt.append("Desafio dominado! Experimente explorar trade-offs de memória ou uma abordagem alternativa.")
        else:
            score = 85
            headline_en = "Accepted (Suboptimal Time Complexity — 85/100)"
            headline_pt = "Aceito (Complexidade Assintótica Subótima — 85/100)"
            summary_en = (
                "Your logic produces the right answers on every test case, but static AST inspection flagged nested loops/recursion above the optimal complexity target."
            )
            summary_pt = (
                "Sua lógica produz respostas corretas em todos os testes, mas a análise estática AST identificou laços aninhados ou recursão acima da complexidade ótima."
            )

        en = PedagogicalFeedback(
            language="en",
            headline=headline_en,
            summary=summary_en,
            complexity_feedback=comp_en,
            strengths=strengths_en,
            next_steps=steps_en,
        )
        pt = PedagogicalFeedback(
            language="pt-BR",
            headline=headline_pt,
            summary=summary_pt,
            complexity_feedback=comp_pt,
            strengths=strengths_pt,
            next_steps=steps_pt,
        )
        return score, {"en": en, "pt-BR": pt}

    # 5. Partial Pass / Wrong Answer / Runtime Error
    pass_ratio = sandbox_result.passed_count / max(1, sandbox_result.total_count)
    base_score = round(pass_ratio * 75)

    if sandbox_result.passed_count > 0:
        strengths_en.insert(
            0,
            f"Passed {sandbox_result.passed_count}/{sandbox_result.total_count} test cases "
            f"({sandbox_result.public_passed}/{sandbox_result.public_total} public, "
            f"{sandbox_result.hidden_passed}/{sandbox_result.hidden_total} hidden).",
        )
        strengths_pt.insert(
            0,
            f"Passou em {sandbox_result.passed_count}/{sandbox_result.total_count} casos de teste "
            f"({sandbox_result.public_passed}/{sandbox_result.public_total} públicos, "
            f"{sandbox_result.hidden_passed}/{sandbox_result.hidden_total} ocultos).",
        )

    if sandbox_result.error_message:
        steps_en.insert(0, f"Fix top-level error: `{sandbox_result.error_message}`")
        steps_pt.insert(0, f"Corrija o erro principal de execução: `{sandbox_result.error_message}`")

    # Inspect failed public vs hidden cases WITHOUT leaking hidden inputs/outputs!
    failed_public = [o for o in sandbox_result.outcomes if not o.is_hidden and not o.passed]
    failed_hidden = [o for o in sandbox_result.outcomes if o.is_hidden and not o.passed]

    if failed_public:
        fp = failed_public[0]
        if fp.error:
            steps_en.insert(
                0,
                f"Public test '{fp.description}' raised `{fp.error}` for input `{fp.args_repr}`.",
            )
            steps_pt.insert(
                0,
                f"O teste público '{fp.description}' lançou `{fp.error}` para a entrada `{fp.args_repr}`.",
            )
        else:
            steps_en.insert(
                0,
                f"Public test '{fp.description}' failed on input `{fp.args_repr}`: expected `{fp.expected_repr}`, got `{fp.actual_repr}`.",
            )
            steps_pt.insert(
                0,
                f"O teste público '{fp.description}' falhou na entrada `{fp.args_repr}`: esperado `{fp.expected_repr}`, obtido `{fp.actual_repr}`.",
            )

    if failed_hidden:
        # Pedagogical hint about edge-case categories WITHOUT exposing secret input or expected output
        hidden_categories = ", ".join(o.description for o in failed_hidden[:2])
        steps_en.append(
            f"Hidden edge-case check failed ({len(failed_hidden)} hidden test(s), e.g., {hidden_categories}). {problem.edge_case_hint_en}"
        )
        steps_pt.append(
            f"Falha em caso(s) de borda oculto(s) ({len(failed_hidden)} teste(s), ex.: {hidden_categories}). {problem.edge_case_hint_pt}"
        )

    if verdict == "RuntimeError":
        headline_en = f"Runtime Error During Evaluation ({base_score}/100)"
        headline_pt = f"Erro em Tempo de Execução ({base_score}/100)"
        summary_en = "Your code raised an unhandled exception on one or more test cases."
        summary_pt = "Seu código lançou uma exceção não tratada em um ou mais casos de teste."
    else:
        headline_en = f"Wrong Answer — Edge Cases Need Attention ({base_score}/100)"
        headline_pt = f"Resposta Incorreta — Atenção aos Casos de Borda ({base_score}/100)"
        summary_en = (
            f"Passed {sandbox_result.passed_count} of {sandbox_result.total_count} tests. Review the failing scenarios and edge-case hints below."
        )
        summary_pt = (
            f"Aprovado em {sandbox_result.passed_count} de {sandbox_result.total_count} testes. Revise os cenários com falha e as dicas pedagógicas abaixo."
        )

    en = PedagogicalFeedback(
        language="en",
        headline=headline_en,
        summary=summary_en,
        complexity_feedback=comp_en,
        strengths=strengths_en,
        next_steps=steps_en,
    )
    pt = PedagogicalFeedback(
        language="pt-BR",
        headline=headline_pt,
        summary=summary_pt,
        complexity_feedback=comp_pt,
        strengths=strengths_pt,
        next_steps=steps_pt,
    )
    return base_score, {"en": en, "pt-BR": pt}
