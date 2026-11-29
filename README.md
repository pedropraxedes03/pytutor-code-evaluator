# PyTutor Code Evaluator

[![Python 3.11+](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero%20(stdlib%20only)-10b981)](#architecture--pipeline)
[![CI](https://github.com/pedropraxedes03/pytutor-code-evaluator/actions/workflows/python-ci.yml/badge.svg)](.github/workflows/python-ci.yml)
[![Bilingual](https://img.shields.io/badge/feedback-EN%20%26%20PT--BR-6366f1)](#bilingual-pedagogical-feedback-en--pt-br)
[![License: MIT](https://img.shields.io/badge/License-MIT-f59e0b.svg)](LICENSE)

> **[English](#overview-en)** | **[Português (PT-BR)](#visão-geral-pt-br)**

An **Automated Python Code Grader, AST Static Complexity Analyzer & Bilingual Pedagogical Feedback Engine** built purely on the Python standard library (`ast`, `tracemalloc`, `subprocess`, `time`, `http.server`, `unittest`) — zero external `pip` dependencies required to run the core engine, CLI, or interactive browser Coding Studio.

Designed by **Pedro Praxedes** (`pedropraxedes03`) at the intersection of **Software Engineering**, **Computer Science Education**, and **AI Code Evaluation**.

---

## Overview (EN)

Traditional unit-test autograders only report binary pass/fail outcomes: a brute-force `O(n^2)` nested-loop submission passes small test suites silently, while a hidden test failure leaves students guessing without actionable guidance.

**PyTutor Code Evaluator** solves both problems through a multi-stage static + dynamic grading pipeline:

1. **Static AST Security & Complexity Gate (`ast_analyzer.py`)**:
   - Catches `SyntaxError` issues with exact line/column caret pointers before spawning a worker.
   - Blocks dangerous imports (`os`, `subprocess`, `sys`, `socket`, `shutil`, `pickle`), dangerous builtins (`eval`, `exec`, `open`, `__import__`), and dunder sandbox-escape chains (`__class__`, `__subclasses__`, `__globals__`).
   - Computes **McCabe Cyclomatic Complexity** per function.
   - Measures **Nested Loop Depth** (`0` -> `O(1)`, `1` -> `O(n)`, `2` -> `O(n^2)`, `3` -> `O(n^3)`) and detects **recursion**, **comprehensions**, and **Python type hints**.
2. **Isolated Subprocess Sandbox Runner (`sandbox_runner.py`)**:
   - Executes untrusted student functions in an isolated Python child process (`python -I -B`) with restricted `__builtins__`.
   - Enforces strict wall-clock timeouts (`TimeLimitExceeded` on infinite loops like `while True: pass`).
   - Tracks per-case execution latency and peak heap memory (`tracemalloc`) across **public** and **hidden** test suites.
3. **Bilingual Pedagogical Feedback Engine (`feedback_engine.py`)**:
   - Synthesizes instructor-grade feedback in both **English (`en`)** and **Brazilian Portuguese (`pt-BR`)**.
   - Rewards optimal `O(n)` / `O(log n)` solutions (`100/100`), flags suboptimal `O(n^2)` brute-force loops (`85/100` with data-structure optimization hints), and guides students through edge cases **without leaking hidden test inputs or answers**.
4. **Interactive Dark-Mode Coding Playground & REST API (`server.py` + `web/index.html`)**:
   - Launch `python -m pytutor.server` to open a LeetCode/EdTech-style grading studio in any browser.

---

## Architecture & Pipeline

```mermaid
flowchart LR
    A["Student Code Submission"] --> B["AST Security & Complexity Gate\n(ast_analyzer.py)"]
    B -- "SyntaxError / Blocked Import" --> E["Bilingual Pedagogical Feedback Engine\n(feedback_engine.py)"]
    B -- "Safe AST + Metrics\n(McCabe, Loop Depth, Hints)" --> C["Isolated Subprocess Runner\n(python -I -B + tracemalloc + Timeout)"]
    D[("Problem Bank\nPublic & Hidden Suites")] --> C
    C -- "Pass/Fail + Latency + Peak RAM\n(or TimeLimitExceeded)" --> E
    E --> F["EvaluationReport JSON / CLI / Web Studio\n(Score 0-100 + EN & PT-BR Coaching)"]
```

### Repository Structure

```text
pytutor-code-evaluator/
├── .github/workflows/
│   └── python-ci.yml              # Matrix CI across Python 3.11, 3.12, and 3.13
├── src/pytutor/
│   ├── __init__.py                # High-level evaluate_submission() pipeline & exports
│   ├── ast_analyzer.py            # McCabe complexity, loop depth, idiom & security AST gate
│   ├── sandbox_runner.py          # Isolated subprocess runner with timeout & tracemalloc
│   ├── feedback_engine.py         # Bilingual (EN & PT-BR) pedagogical feedback synthesizer
│   ├── problem_bank.py            # 5 classic CS challenges with public & hidden test suites
│   ├── cli.py                     # CLI grader & 5-scenario live showcase (--demo)
│   ├── server.py                  # Zero-dependency ThreadingHTTPServer REST API
│   └── web/index.html             # Single-page dark-mode Coding Playground Studio
├── tests/
│   ├── test_ast_analyzer.py       # Static analysis, complexity & security gate unit tests
│   ├── test_evaluator_and_sandbox.py # Grading, TLE timeout & hidden-test privacy tests
│   └── test_server_and_cli.py     # HTTP REST API & CLI integration tests
├── LICENSE                        # MIT License (Pedro Praxedes)
├── pyproject.toml                 # Modern PEP 621 packaging metadata & console scripts
└── README.md
```

---

## Built-in CS Problem Bank

| Problem ID | Challenge | Target Time | Target Space | Core Concept |
| :--- | :--- | :---: | :---: | :--- |
| `two_sum` | Two Sum / Soma de Dois Números | `O(n)` | `O(n)` | Hash map (`dict`) complement lookup |
| `is_palindrome` | Valid Alphanumeric Palindrome | `O(n)` | `O(1)` | Two-pointer inward scan |
| `fibonacci_dp` | Nth Fibonacci (Dynamic Programming) | `O(n)` | `O(1)` | Bottom-up state transition vs `O(2^n)` tree |
| `valid_parentheses` | Valid Parentheses Stack | `O(n)` | `O(n)` | LIFO stack matching & boundary checks |
| `binary_search` | Binary Search / Busca Binária | `O(log n)` | `O(1)` | Halving interval invariants |

---

## Quickstart

No third-party packages are needed! Run directly from source with Python 3.11+:

```bash
# Clone the repository
git clone https://github.com/pedropraxedes03/pytutor-code-evaluator.git
cd pytutor-code-evaluator

# Optional: editable install to register `pytutor-cli` and `pytutor-server` commands
pip install -e .
```

### 1. Run the Live 5-Scenario Grading Demo (CLI)

```bash
# Linux / macOS
PYTHONPATH=src python3 -m pytutor.cli --demo

# Windows PowerShell
$env:PYTHONPATH="src"; python -m pytutor.cli --demo
```

Sample CLI Output:

```text
PyTutor Code Evaluator v1.0.0 — Live Grading & AST Analysis Demo
====================================================================================================
Scenario                          | Problem           | Verdict           |   Score | Complexity |   Time
----------------------------------------------------------------------------------------------------
1. Optimal Hash-Map O(n)          | two_sum           | Accepted          | 100/100 | O(n)       |  203ms
2. Suboptimal Brute-Force O(n^2)  | two_sum           | Accepted          |  85/100 | O(n^2)     |  190ms
3. Hidden Edge-Case Failure       | valid_parentheses | WrongAnswer       |  64/100 | O(n)       |  215ms
4. Infinite Loop Timeout          | binary_search     | TimeLimitExceeded |  10/100 | O(n)       |  813ms
5. Malicious Import Blocked       | two_sum           | SecurityBlocked   |   0/100 | BLOCKED    |   0ms*
----------------------------------------------------------------------------------------------------
* 0ms indicates submission was intercepted statically by the AST Security/Syntax Gate before execution.
```

### 2. Launch the Interactive Web Coding Playground

```bash
# Linux / macOS
PYTHONPATH=src python3 -m pytutor.server --port 8000

# Windows PowerShell
$env:PYTHONPATH="src"; python -m pytutor.server --port 8000
```

Open `http://127.0.0.1:8000` in your browser to write solutions, switch instantaneously between **EN** and **PT-BR** pedagogical feedback, and test preset scenarios (`Optimal O(n)`, `Brute-Force O(n^2)`, `Infinite Loop TLE`, and `Blocked Security Gate`).

### 3. Run the Automated Test Suite

```bash
# Linux / macOS
PYTHONPATH=src python3 -m unittest discover -s tests -v

# Windows PowerShell
$env:PYTHONPATH="src"; python -m unittest discover -s tests -v
```

---

## REST API Contract

### `GET /api/problems`
Returns public metadata, starter code, and public test cases for all 5 challenges (hidden test inputs and expected outputs are never exposed).

### `POST /api/evaluate`
Evaluates a Python submission statically and dynamically.

**Request Body:**
```json
{
  "problem_id": "two_sum",
  "code": "def two_sum(nums: list[int], target: int) -> list[int]:\n    seen = {}\n    for i, v in enumerate(nums):\n        if target - v in seen:\n            return [seen[target - v], i]\n        seen[v] = i\n    return []\n",
  "timeout_seconds": 1.2
}
```

**Response (`200 OK`):**
```json
{
  "problem_id": "two_sum",
  "verdict": "Accepted",
  "score": 100,
  "ast_analysis": {
    "syntax_valid": true,
    "is_safe": true,
    "cyclomatic_complexity": 3,
    "max_loop_depth": 1,
    "estimated_time_complexity": "O(n)",
    "uses_recursion": false,
    "uses_list_comprehension": false,
    "uses_type_hints": true
  },
  "feedback": {
    "en": {
      "headline": "Accepted — Optimal O(n) Solution (100/100)",
      "complexity_feedback": "Optimal structural complexity! Loop nesting depth is 1 (O(n)), matching the O(n) target."
    },
    "pt-BR": {
      "headline": "Aceito — Solução Ótima O(n) (100/100)",
      "complexity_feedback": "Complexidade estrutural ótima! Profundidade de laços igual a 1 (O(n)), alinhada à meta O(n)."
    }
  }
}
```

---

## Visão Geral (PT-BR)

**PyTutor Code Evaluator** é um **Avaliador Automatizado de Código Python, Analisador Estático de Complexidade via AST e Motor Bilíngue de Feedback Pedagógico**, construído 100% com a biblioteca padrão do Python (`ast`, `tracemalloc`, `subprocess`, `http.server`, `unittest`) — zero dependências externas necessárias.

### Principais Diferenciais Técnicos e Pedagógicos

- **Barreira Estática de Segurança (`ast_analyzer.py`)**: Inspeciona a Árvore Sintática Abstrata (AST) *antes* de qualquer execução, bloqueando importações críticas (`os`, `subprocess`, `sys`, `socket`), chamadas proibidas (`eval`, `exec`, `open`, `__import__`) e tentativas de escape via atributos dunder (`__subclasses__`, `__globals__`).
- **Métricas Estruturais e Assintóticas**: Calcula a **Complexidade Ciclomática de McCabe**, mede a **profundidade de laços aninhados** (identificando soluções força-bruta `O(n^2)` ou `O(n^3)` quando `O(n)` é esperado) e reconhece boas práticas como *type hints*, recursão e *list comprehensions*.
- **Execução Isolada com Timeout Rígido (`sandbox_runner.py`)**: Roda o código do estudante em um subprocesso Python isolado (`-I -B`), protegendo contra loops infinitos (`while True: pass` -> `TimeLimitExceeded`) e medindo memória de pico com `tracemalloc`.
- **Feedback Pedagógico sem Vazamento de Testes Ocultos (`feedback_engine.py`)**: Gera orientações detalhadas em **Português (`pt-BR`)** e **Inglês (`en`)**, elogiando pontos fortes e sugerindo otimizações (como uso de *hash maps* `dict` ou programação dinâmica) sem revelar as entradas/saídas secretas dos casos de borda ocultos.

### Como Executar Rapidamente

```powershell
# Executar demonstração completa via CLI (5 cenários de avaliação)
$env:PYTHONPATH="src"; python -m pytutor.cli --demo

# Iniciar o Playground Web Interativo + API REST em http://127.0.0.1:8000
$env:PYTHONPATH="src"; python -m pytutor.server --port 8000

# Rodar a suíte completa de testes automatizados (21 testes)
$env:PYTHONPATH="src"; python -m unittest discover -s tests -v
```

---

## Author / Autor

**Pedro Praxedes** — Software Developer, Computing & AI Instructor, M.Sc. Computer Science Student (UEL).
- GitHub: [@pedropraxedes03](https://github.com/pedropraxedes03)
- License: [MIT](LICENSE)
