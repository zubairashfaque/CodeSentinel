"""Template-based finding enrichment with RCA, impact, and best practice data."""

from __future__ import annotations

from dataclasses import dataclass

from src.graph.state import Finding


@dataclass
class EnrichedFinding:
    """A finding enriched with root cause, impact, and solution data."""

    finding: Finding
    root_cause: str
    impact: str
    solution: str
    best_practice_name: str
    best_practice_url: str
    best_practice_points: list[str]


# Knowledge base mapping agent categories to enrichment data
ENRICHMENT_DB: dict[str, dict] = {
    "security": {
        "root_causes": [
            "Insufficient input validation or sanitization",
            "Hard-coded credentials or secrets in source code",
            "Missing authentication or authorization checks",
            "Use of insecure cryptographic algorithms or protocols",
            "Improper error handling exposing sensitive information",
        ],
        "impact_if_ignored": (
            "Can lead to data breaches, unauthorized access, remote code execution, "
            "or compliance violations. Security findings in production code represent "
            "direct risk to users and the organization."
        ),
        "solution_patterns": [
            "Validate and sanitize all user inputs at system boundaries",
            "Use parameterized queries instead of string concatenation",
            "Store secrets in environment variables or a secrets manager",
            "Apply the principle of least privilege for access control",
            "Use established, up-to-date cryptographic libraries",
        ],
        "best_practice": {
            "name": "OWASP Secure Coding Practices",
            "url": "https://owasp.org/www-project-secure-coding-practices-quick-reference-guide/",
            "points": [
                "Validate all input on a trusted system",
                "Use parameterized queries for database access",
                "Encode output to prevent injection",
                "Implement proper error handling without exposing internals",
                "Use strong authentication and session management",
            ],
        },
    },
    "style_formatting": {
        "root_causes": [
            "Inconsistent code formatting across the codebase",
            "Missing or misconfigured linter/formatter setup",
            "Deviations from project style guide or PEP 8",
            "Inconsistent naming conventions (mixedCase vs snake_case)",
        ],
        "impact_if_ignored": (
            "Reduces code readability and increases cognitive load during reviews. "
            "Inconsistent style leads to unnecessary merge conflicts and slows "
            "onboarding of new contributors."
        ),
        "solution_patterns": [
            "Configure and enforce auto-formatting tools (Black, Ruff)",
            "Add pre-commit hooks to catch style issues before commit",
            "Follow PEP 8 naming conventions consistently",
            "Use consistent import ordering with isort",
        ],
        "best_practice": {
            "name": "PEP 8 — Style Guide for Python Code",
            "url": "https://peps.python.org/pep-0008/",
            "points": [
                "Use 4 spaces per indentation level",
                "Limit lines to 79-100 characters",
                "Use snake_case for functions and variables",
                "Use CamelCase for class names",
                "Group imports: stdlib, third-party, local",
            ],
        },
    },
    "docs_types": {
        "root_causes": [
            "Missing or incomplete docstrings on public APIs",
            "Missing type annotations on function signatures",
            "Outdated documentation that doesn't match current behavior",
            "Incomplete type stubs for complex data structures",
        ],
        "impact_if_ignored": (
            "Reduces maintainability and makes the codebase harder to understand. "
            "Missing type annotations prevent static analysis tools from catching bugs "
            "and reduce IDE support for developers."
        ),
        "solution_patterns": [
            "Add Google/NumPy-style docstrings to all public functions and classes",
            "Add type annotations to all function parameters and return values",
            "Use mypy or pyright for static type checking in CI",
            "Keep docstrings in sync with code changes",
        ],
        "best_practice": {
            "name": "PEP 257 & PEP 484 — Docstrings & Type Hints",
            "url": "https://peps.python.org/pep-0484/",
            "points": [
                "All public modules, functions, classes should have docstrings",
                "Use type hints for function signatures",
                "Use Optional[] for parameters that accept None",
                "Document raised exceptions in docstrings",
                "Run mypy with strict mode in CI",
            ],
        },
    },
    "static_analysis": {
        "root_causes": [
            "Unreachable or dead code paths",
            "Unused variables or imports",
            "Potential null/None dereferences",
            "Complex or deeply nested control flow",
            "Missing error handling for expected failure modes",
        ],
        "impact_if_ignored": (
            "Static analysis issues often indicate latent bugs that manifest under "
            "specific conditions. Ignoring them increases technical debt and makes "
            "future debugging significantly harder."
        ),
        "solution_patterns": [
            "Remove unused imports and dead code",
            "Simplify nested conditionals with early returns",
            "Add explicit None checks before dereferencing",
            "Reduce cyclomatic complexity by extracting helper functions",
            "Handle all expected exception types explicitly",
        ],
        "best_practice": {
            "name": "Pylint & Ruff — Python Static Analysis",
            "url": "https://pylint.readthedocs.io/en/stable/",
            "points": [
                "Run linters as part of CI/CD pipeline",
                "Keep cyclomatic complexity under 10 per function",
                "Avoid bare except clauses",
                "Use explicit type conversions instead of implicit coercion",
                "Address warnings rather than suppressing them",
            ],
        },
    },
    "performance": {
        "root_causes": [
            "Inefficient algorithm choice (O(n^2) where O(n) is possible)",
            "Unnecessary repeated computation inside loops",
            "Missing caching for expensive operations",
            "Blocking I/O in performance-critical paths",
            "Excessive memory allocation or data copying",
        ],
        "impact_if_ignored": (
            "Performance issues compound as data grows. What works fine for 100 records "
            "may become unusable at 100K. Ignoring performance findings leads to degraded "
            "user experience and increased infrastructure costs."
        ),
        "solution_patterns": [
            "Use appropriate data structures (set for lookups, deque for queues)",
            "Cache expensive computations with functools.lru_cache",
            "Move invariant computations outside loops",
            "Use generators for large data processing pipelines",
            "Profile before optimizing — measure, don't guess",
        ],
        "best_practice": {
            "name": "Python Performance Best Practices",
            "url": "https://docs.python.org/3/howto/sorting.html",
            "points": [
                "Use built-in functions and operators (they're C-optimized)",
                "Prefer list comprehensions over manual loops",
                "Use collections module (Counter, defaultdict, deque)",
                "Avoid premature optimization — profile first",
                "Consider async I/O for I/O-bound workloads",
            ],
        },
    },
    "architecture": {
        "root_causes": [
            "Tight coupling between modules that should be independent",
            "Violation of single responsibility principle",
            "Missing abstraction layer for external dependencies",
            "Circular dependencies between packages",
            "God classes or functions with too many responsibilities",
        ],
        "impact_if_ignored": (
            "Architectural issues make the system increasingly rigid and hard to change. "
            "They slow development velocity, make testing difficult, and increase the "
            "blast radius of changes."
        ),
        "solution_patterns": [
            "Apply dependency injection for external services",
            "Use interfaces/protocols to define contracts between layers",
            "Break large modules into focused, single-responsibility units",
            "Eliminate circular dependencies with dependency inversion",
            "Keep the dependency graph acyclic and well-layered",
        ],
        "best_practice": {
            "name": "SOLID Principles & Clean Architecture",
            "url": "https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html",
            "points": [
                "Single Responsibility — one reason to change per module",
                "Open/Closed — extend behavior without modifying existing code",
                "Dependency Inversion — depend on abstractions, not concretions",
                "Keep business logic independent of frameworks",
                "Favor composition over inheritance",
            ],
        },
    },
    "test_quality": {
        "root_causes": [
            "Insufficient test coverage for changed code paths",
            "Tests that verify implementation details instead of behavior",
            "Missing edge case and error path testing",
            "Flaky tests due to timing, ordering, or shared state",
            "Test code that is harder to maintain than production code",
        ],
        "impact_if_ignored": (
            "Low test quality gives false confidence. Tests that don't catch regressions "
            "are worse than no tests because they slow down development without providing "
            "safety. Test gaps tend to align with where bugs appear in production."
        ),
        "solution_patterns": [
            "Write tests for behavior, not implementation",
            "Cover happy path, error paths, and edge cases",
            "Use descriptive test names that explain expected behavior",
            "Isolate tests — no shared mutable state between test cases",
            "Use fixtures and factories for test data setup",
        ],
        "best_practice": {
            "name": "Python Testing Best Practices with pytest",
            "url": "https://docs.pytest.org/en/stable/goodpractices.html",
            "points": [
                "Name tests clearly: test_<what>_<when>_<expected>",
                "Use pytest fixtures for reusable setup",
                "Aim for behavioral coverage, not line coverage",
                "Keep tests fast — mock external I/O",
                "Test one concept per test function",
            ],
        },
    },
    "general": {
        "root_causes": [
            "Code complexity exceeding maintainable thresholds",
            "Missing or insufficient error handling",
            "Deviation from established project patterns",
            "Incomplete implementation of the intended feature",
        ],
        "impact_if_ignored": (
            "General code quality issues accumulate over time, increasing maintenance "
            "burden and making the codebase harder to work with for all contributors."
        ),
        "solution_patterns": [
            "Follow established patterns in the existing codebase",
            "Add appropriate error handling for failure modes",
            "Keep functions focused and under 30 lines where possible",
            "Write self-documenting code with clear naming",
        ],
        "best_practice": {
            "name": "The Zen of Python (PEP 20)",
            "url": "https://peps.python.org/pep-0020/",
            "points": [
                "Explicit is better than implicit",
                "Simple is better than complex",
                "Readability counts",
                "Errors should never pass silently",
                "If the implementation is hard to explain, it's a bad idea",
            ],
        },
    },
}


def _pick_root_cause(agent: str, message: str) -> str:
    """Select the most relevant root cause for a finding."""
    db = ENRICHMENT_DB.get(agent, ENRICHMENT_DB["general"])
    causes = db["root_causes"]
    # Simple heuristic: check for keyword overlap
    msg_lower = message.lower()
    for cause in causes:
        # If any significant word from the cause appears in the message, prefer it
        words = [w for w in cause.lower().split() if len(w) > 4]
        if any(w in msg_lower for w in words):
            return cause
    return causes[0]


def _pick_solution(agent: str, message: str) -> str:
    """Select the most relevant solution pattern for a finding."""
    db = ENRICHMENT_DB.get(agent, ENRICHMENT_DB["general"])
    solutions = db["solution_patterns"]
    msg_lower = message.lower()
    for sol in solutions:
        words = [w for w in sol.lower().split() if len(w) > 4]
        if any(w in msg_lower for w in words):
            return sol
    return solutions[0]


def enrich_finding(finding: Finding) -> EnrichedFinding:
    """Enrich a finding with root cause, impact, solution, and best practice data.

    Args:
        finding: The original Finding object.

    Returns:
        EnrichedFinding with all enrichment fields populated.
    """
    agent = finding.agent
    db = ENRICHMENT_DB.get(agent, ENRICHMENT_DB["general"])
    bp = db["best_practice"]

    return EnrichedFinding(
        finding=finding,
        root_cause=_pick_root_cause(agent, finding.message),
        impact=db["impact_if_ignored"],
        solution=finding.suggestion if finding.suggestion else _pick_solution(agent, finding.message),
        best_practice_name=bp["name"],
        best_practice_url=bp["url"],
        best_practice_points=bp["points"],
    )
