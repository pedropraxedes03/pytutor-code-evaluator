"""
Curated Computer Science Problem Bank for PyTutor Code Evaluator.

Includes 5 classic algorithmic challenges with bilingual prompts (EN & PT-BR),
starter templates, optimal reference solutions, complexity targets, pedagogical
hints, and public + hidden test suites:
  1. `two_sum`
  2. `is_palindrome`
  3. `fibonacci_dp`
  4. `valid_parentheses`
  5. `binary_search`
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class TestCase:
    args: list[Any]
    expected: Any
    description: str
    is_hidden: bool = False
    kwargs: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ProblemSpec:
    id: str
    function_name: str
    difficulty: str
    title_en: str
    title_pt: str
    description_en: str
    description_pt: str
    target_time_complexity: str
    target_space_complexity: str
    max_optimal_loop_depth: int
    discourage_naive_recursion: bool
    starter_code: str
    reference_solution: str
    optimization_hint_en: str
    optimization_hint_pt: str
    edge_case_hint_en: str
    edge_case_hint_pt: str
    test_cases: list[TestCase] = field(default_factory=list)

    def to_public_dict(self) -> dict[str, Any]:
        """Serialize problem metadata for REST clients without leaking hidden test values."""
        return {
            "id": self.id,
            "function_name": self.function_name,
            "difficulty": self.difficulty,
            "title": {"en": self.title_en, "pt-BR": self.title_pt},
            "description": {"en": self.description_en, "pt-BR": self.description_pt},
            "target_time_complexity": self.target_time_complexity,
            "target_space_complexity": self.target_space_complexity,
            "max_optimal_loop_depth": self.max_optimal_loop_depth,
            "starter_code": self.starter_code,
            "public_test_cases": [
                {
                    "description": tc.description,
                    "args": tc.args,
                    "expected": tc.expected,
                }
                for tc in self.test_cases
                if not tc.is_hidden
            ],
            "hidden_test_count": sum(1 for tc in self.test_cases if tc.is_hidden),
        }


PROBLEMS: dict[str, ProblemSpec] = {
    "two_sum": ProblemSpec(
        id="two_sum",
        function_name="two_sum",
        difficulty="Easy",
        title_en="Two Sum",
        title_pt="Soma de Dois Números (Two Sum)",
        description_en=(
            "Given a list of integers `nums` and an integer `target`, return the indices `[i, j]` "
            "(`i < j`) of the two numbers that add up to `target`. Assume at most one valid pair exists; "
            "return `[]` if no pair sums to `target`."
        ),
        description_pt=(
            "Dada uma lista de inteiros `nums` e um inteiro `target`, retorne os índices `[i, j]` "
            "(`i < j`) dos dois elementos cuja soma seja igual a `target`. Caso nenhum par exista, retorne `[]`."
        ),
        target_time_complexity="O(n)",
        target_space_complexity="O(n)",
        max_optimal_loop_depth=1,
        discourage_naive_recursion=False,
        starter_code=(
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    # Write your O(n) solution using a hash map (dict)\n"
            "    seen: dict[int, int] = {}\n"
            "    for idx, value in enumerate(nums):\n"
            "        pass\n"
            "    return []\n"
        ),
        reference_solution=(
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    seen: dict[int, int] = {}\n"
            "    for idx, value in enumerate(nums):\n"
            "        complement = target - value\n"
            "        if complement in seen:\n"
            "            return [seen[complement], idx]\n"
            "        seen[value] = idx\n"
            "    return []\n"
        ),
        optimization_hint_en=(
            "Replace nested O(n^2) loops with a single pass using a `dict` (`seen[value] = index`) "
            "to look up `target - value` in O(1) average time."
        ),
        optimization_hint_pt=(
            "Substitua os laços aninhados O(n^2) por uma única passagem usando um dicionário (`dict`) "
            "para consultar o complemento `target - value` em tempo médio O(1)."
        ),
        edge_case_hint_en=(
            "Check duplicate values (e.g., `[3, 3]` for target `6`), negative integers, zeros, "
            "and never reusing the exact same element index twice."
        ),
        edge_case_hint_pt=(
            "Verifique elementos duplicados (ex.: `[3, 3]` para alvo `6`), números negativos, zeros "
            "e garanta que o mesmo índice não seja reutilizado duas vezes."
        ),
        test_cases=[
            TestCase(args=[[2, 7, 11, 15], 9], expected=[0, 1], description="Standard positive pair"),
            TestCase(args=[[3, 2, 4], 6], expected=[1, 2], description="Non-zero starting index (avoid self-reuse)"),
            TestCase(args=[[3, 3], 6], expected=[0, 1], description="Duplicate values summing to target"),
            TestCase(args=[[-5, 12, -3, 8], -8], expected=[0, 2], description="Negative numbers", is_hidden=True),
            TestCase(args=[[0, 4, 3, 0], 0], expected=[0, 3], description="Zero values edge case", is_hidden=True),
            TestCase(args=[[1, 5, 9], 20], expected=[], description="No valid pair exists", is_hidden=True),
        ],
    ),
    "is_palindrome": ProblemSpec(
        id="is_palindrome",
        function_name="is_palindrome",
        difficulty="Easy",
        title_en="Valid Alphanumeric Palindrome",
        title_pt="Palíndromo Alfanumérico Válido",
        description_en=(
            "Given a string `text`, return `True` if it reads the same forward and backward after "
            "converting uppercase letters to lowercase and ignoring all non-alphanumeric characters."
        ),
        description_pt=(
            "Dada uma string `text`, retorne `True` se ela for lida da mesma forma de trás para frente "
            "após converter letras para minúsculas e ignorar caracteres não alfanuméricos."
        ),
        target_time_complexity="O(n)",
        target_space_complexity="O(1) / O(n)",
        max_optimal_loop_depth=1,
        discourage_naive_recursion=True,
        starter_code=(
            "def is_palindrome(text: str) -> bool:\n"
            "    # Two-pointer or filtered O(n) check\n"
            "    pass\n"
        ),
        reference_solution=(
            "def is_palindrome(text: str) -> bool:\n"
            "    left, right = 0, len(text) - 1\n"
            "    while left < right:\n"
            "        if not text[left].isalnum():\n"
            "            left += 1\n"
            "        elif not text[right].isalnum():\n"
            "            right -= 1\n"
            "        else:\n"
            "            if text[left].lower() != text[right].lower():\n"
            "                return False\n"
            "            left += 1\n"
            "            right -= 1\n"
            "    return True\n"
        ),
        optimization_hint_en=(
            "Use two pointers (`left`, `right`) advancing inward in a single O(n) pass, or filter alphanumeric characters once."
        ),
        optimization_hint_pt=(
            "Utilize dois ponteiros (`left`, `right`) convergindo em uma única passagem O(n), ou filtre os caracteres alfanuméricos uma única vez."
        ),
        edge_case_hint_en=(
            "Consider empty strings, strings containing only punctuation/spaces, and mixed numeric + alphabetic characters."
        ),
        edge_case_hint_pt=(
            "Considere strings vazias, strings contendo apenas pontuação/espaços e dígitos numéricos misturados com letras."
        ),
        test_cases=[
            TestCase(args=["A man, a plan, a canal: Panama"], expected=True, description="Classic sentence with punctuation"),
            TestCase(args=["race a car"], expected=False, description="Non-palindrome phrase"),
            TestCase(args=[" "], expected=True, description="Whitespace-only string"),
            TestCase(args=["0P"], expected=False, description="Digit mixed with letter", is_hidden=True),
            TestCase(args=["Socorram-me, subi no onibus em Marrocos!"], expected=True, description="PT-BR classic palindrome", is_hidden=True),
            TestCase(args=[",,,!!!"], expected=True, description="Symbols-only string", is_hidden=True),
        ],
    ),
    "fibonacci_dp": ProblemSpec(
        id="fibonacci_dp",
        function_name="fibonacci_dp",
        difficulty="Easy-Medium",
        title_en="Nth Fibonacci (Dynamic Programming)",
        title_pt="N-ésimo Fibonacci (Programação Dinâmica)",
        description_en=(
            "Given a non-negative integer `n`, return the `n`-th Fibonacci number where "
            "`F(0) = 0`, `F(1) = 1`, and `F(n) = F(n - 1) + F(n - 2)` for `n >= 2`. "
            "Must run in O(n) time (naive O(2^n) recursion will time out on larger inputs!)."
        ),
        description_pt=(
            "Dado um inteiro não negativo `n`, retorne o `n`-ésimo número de Fibonacci onde "
            "`F(0) = 0`, `F(1) = 1` e `F(n) = F(n - 1) + F(n - 2)` para `n >= 2`. "
            "Deve executar em tempo O(n) (recursão ingênua O(2^n) excederá o tempo limite!)."
        ),
        target_time_complexity="O(n)",
        target_space_complexity="O(1)",
        max_optimal_loop_depth=1,
        discourage_naive_recursion=True,
        starter_code=(
            "def fibonacci_dp(n: int) -> int:\n"
            "    # Iterative O(n) dynamic programming with O(1) state variables\n"
            "    pass\n"
        ),
        reference_solution=(
            "def fibonacci_dp(n: int) -> int:\n"
            "    if n <= 1:\n"
            "        return n\n"
            "    prev, curr = 0, 1\n"
            "    for _ in range(2, n + 1):\n"
            "        prev, curr = curr, prev + curr\n"
            "    return curr\n"
        ),
        optimization_hint_en=(
            "Avoid unmemoized `fib(n-1) + fib(n-2)` recursion, which branches in O(2^n). "
            "Track just the previous two values (`prev, curr = curr, prev + curr`) in a single `for` loop."
        ),
        optimization_hint_pt=(
            "Evite a recursão direta `fib(n-1) + fib(n-2)` sem memoização, que cresce em O(2^n). "
            "Mantenha apenas os dois últimos valores (`prev, curr = curr, prev + curr`) em um único laço `for`."
        ),
        edge_case_hint_en=(
            "Verify base cases `n = 0` (returns `0`) and `n = 1` (returns `1`), as well as larger inputs like `n = 50`."
        ),
        edge_case_hint_pt=(
            "Verifique os casos base `n = 0` (retorna `0`) e `n = 1` (retorna `1`), além de entradas maiores como `n = 50`."
        ),
        test_cases=[
            TestCase(args=[0], expected=0, description="Base case n=0"),
            TestCase(args=[1], expected=1, description="Base case n=1"),
            TestCase(args=[10], expected=55, description="Small n=10"),
            TestCase(args=[2], expected=1, description="Boundary n=2", is_hidden=True),
            TestCase(args=[35], expected=9227465, description="Medium n=35 (exposes naive recursion)", is_hidden=True),
            TestCase(args=[50], expected=12586269025, description="Large n=50 DP stress check", is_hidden=True),
        ],
    ),
    "valid_parentheses": ProblemSpec(
        id="valid_parentheses",
        function_name="valid_parentheses",
        difficulty="Easy-Medium",
        title_en="Valid Parentheses Stack",
        title_pt="Validação de Parênteses com Pilha",
        description_en=(
            "Given a string `s` containing `'('`, `')'`, `'{'`, `'}'`, `'['`, and `']'`, return `True` "
            "if every opening bracket is closed by the same type of bracket in the proper LIFO order."
        ),
        description_pt=(
            "Dada uma string `s` contendo `'('`, `')'`, `'{'`, `'}'`, `'['` e `']'`, retorne `True` "
            "se todos os delimitadores abertos forem fechados pelo mesmo tipo e na ordem LIFO correta."
        ),
        target_time_complexity="O(n)",
        target_space_complexity="O(n)",
        max_optimal_loop_depth=1,
        discourage_naive_recursion=False,
        starter_code=(
            "def valid_parentheses(s: str) -> bool:\n"
            "    stack: list[str] = []\n"
            "    pairs = {')': '(', ']': '[', '}': '{'}\n"
            "    # Push openings, match closings in O(n)\n"
            "    pass\n"
        ),
        reference_solution=(
            "def valid_parentheses(s: str) -> bool:\n"
            "    stack: list[str] = []\n"
            "    pairs = {')': '(', ']': '[', '}': '{'}\n"
            "    for ch in s:\n"
            "        if ch in pairs:\n"
            "            if not stack or stack.pop() != pairs[ch]:\n"
            "                return False\n"
            "        else:\n"
            "            stack.append(ch)\n"
            "    return len(stack) == 0\n"
        ),
        optimization_hint_en=(
            "Repeated `while '()' in s: s = s.replace(...)` runs in O(n^2) time! Use a LIFO `stack` list in a single O(n) pass."
        ),
        optimization_hint_pt=(
            "Substituições repetidas `while '()' in s: s = s.replace(...)` custam O(n^2)! Use uma pilha (`list`) em uma única passagem O(n)."
        ),
        edge_case_hint_en=(
            "Check strings that start with a closing bracket (`')'`), strings with leftover unclosed openings (`'((('`), and empty strings (`''`)."
        ),
        edge_case_hint_pt=(
            "Teste strings iniciadas por fechamento (`')'`), strings apenas com aberturas pendentes (`'((('`) e a string vazia (`''`)."
        ),
        test_cases=[
            TestCase(args=["()[]{}"], expected=True, description="Sequential pairs"),
            TestCase(args=["([{}])"], expected=True, description="Nested symmetric brackets"),
            TestCase(args=["(]"], expected=False, description="Mismatched bracket types"),
            TestCase(args=["([)]"], expected=False, description="Crossed interleaving order", is_hidden=True),
            TestCase(args=["((("], expected=False, description="Unclosed opening brackets", is_hidden=True),
            TestCase(args=["]"], expected=False, description="Single closing bracket on empty stack", is_hidden=True),
            TestCase(args=[""], expected=True, description="Empty string", is_hidden=True),
        ],
    ),
    "binary_search": ProblemSpec(
        id="binary_search",
        function_name="binary_search",
        difficulty="Easy",
        title_en="Binary Search",
        title_pt="Busca Binária (Binary Search)",
        description_en=(
            "Given a sorted ascending list of distinct integers `nums` and an integer `target`, "
            "return the index of `target` if present, or `-1` otherwise, using binary search."
        ),
        description_pt=(
            "Dada uma lista ordenada em ordem crescente `nums` e um inteiro `target`, "
            "retorne o índice de `target` se existir, ou `-1` caso contrário, utilizando busca binária."
        ),
        target_time_complexity="O(log n)",
        target_space_complexity="O(1)",
        max_optimal_loop_depth=1,
        discourage_naive_recursion=False,
        starter_code=(
            "def binary_search(nums: list[int], target: int) -> int:\n"
            "    left, right = 0, len(nums) - 1\n"
            "    while left <= right:\n"
            "        pass\n"
            "    return -1\n"
        ),
        reference_solution=(
            "def binary_search(nums: list[int], target: int) -> int:\n"
            "    left, right = 0, len(nums) - 1\n"
            "    while left <= right:\n"
            "        mid = (left + right) // 2\n"
            "        if nums[mid] == target:\n"
            "            return mid\n"
            "        if nums[mid] < target:\n"
            "            left = mid + 1\n"
            "        else:\n"
            "            right = mid - 1\n"
            "    return -1\n"
        ),
        optimization_hint_en=(
            "Halve the search interval `[left, right]` on every iteration with `mid = (left + right) // 2`, "
            "updating `left = mid + 1` or `right = mid - 1` so the loop always terminates."
        ),
        optimization_hint_pt=(
            "Divida o intervalo `[left, right]` ao meio a cada iteração com `mid = (left + right) // 2`, "
            "atualizando `left = mid + 1` ou `right = mid - 1` para evitar loop infinito."
        ),
        edge_case_hint_en=(
            "Check empty lists (`[]`), single-element lists (`[5]`), and targets located at index `0` or `len(nums) - 1`."
        ),
        edge_case_hint_pt=(
            "Verifique listas vazias (`[]`), listas de um único elemento (`[5]`) e alvos na primeira ou última posição."
        ),
        test_cases=[
            TestCase(args=[[-1, 0, 3, 5, 9, 12], 9], expected=4, description="Target present in upper half"),
            TestCase(args=[[-1, 0, 3, 5, 9, 12], 2], expected=-1, description="Target absent between elements"),
            TestCase(args=[[5], 5], expected=0, description="Single-element match"),
            TestCase(args=[[], 7], expected=-1, description="Empty array edge case", is_hidden=True),
            TestCase(args=[[10, 20, 30, 40], 10], expected=0, description="First element boundary", is_hidden=True),
            TestCase(args=[[10, 20, 30, 40], 40], expected=3, description="Last element boundary", is_hidden=True),
        ],
    ),
}


def get_problem(problem_id: str) -> ProblemSpec:
    """Return a `ProblemSpec` by ID, raising `KeyError` if unknown."""
    if problem_id not in PROBLEMS:
        available = ", ".join(sorted(PROBLEMS))
        raise KeyError(f"Unknown problem_id '{problem_id}'. Available problems: {available}")
    return PROBLEMS[problem_id]


def list_problems() -> list[dict[str, Any]]:
    """Return serialized public specifications for all built-in problems."""
    return [spec.to_public_dict() for spec in PROBLEMS.values()]
