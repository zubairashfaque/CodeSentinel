"""AST-based code analysis visitors."""

from __future__ import annotations

import ast
from pathlib import Path

from loguru import logger

from src.graph.state import Finding, Severity


def _parse_file(file_path: str) -> ast.AST | None:
    """Parse a Python file into an AST."""
    try:
        source = Path(file_path).read_text(encoding="utf-8")
        return ast.parse(source, filename=file_path)
    except (SyntaxError, FileNotFoundError) as e:
        logger.warning("Could not parse {}: {}", file_path, e)
        return None


def check_function_length(file_path: str, max_lines: int = 50) -> list[Finding]:
    """Check for overly long functions."""
    tree = _parse_file(file_path)
    if tree is None:
        return []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            length = node.end_lineno - node.lineno + 1 if node.end_lineno else 0
            if length > max_lines:
                findings.append(
                    Finding(
                        agent="ast_visitor",
                        severity=Severity.MEDIUM,
                        category="function-length",
                        file=file_path,
                        line=node.lineno,
                        message=f"Function '{node.name}' is {length} lines (max {max_lines})",
                        suggestion="Consider breaking into smaller functions",
                    )
                )
    return findings


def check_docstrings(file_path: str) -> list[Finding]:
    """Check for missing docstrings on public functions and classes."""
    tree = _parse_file(file_path)
    if tree is None:
        return []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name.startswith("_"):
                continue
            if not (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
            ):
                kind = "class" if isinstance(node, ast.ClassDef) else "function"
                findings.append(
                    Finding(
                        agent="ast_visitor",
                        severity=Severity.LOW,
                        category="missing-docstring",
                        file=file_path,
                        line=node.lineno,
                        message=f"Public {kind} '{node.name}' missing docstring",
                        suggestion=f"Add a docstring to {kind} '{node.name}'",
                    )
                )
    return findings


def check_global_mutable_state(file_path: str) -> list[Finding]:
    """Check for mutable global state (module-level lists, dicts, sets)."""
    tree = _parse_file(file_path)
    if tree is None:
        return []

    findings: list[Finding] = []
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (
                    isinstance(target, ast.Name)
                    and not target.id.startswith("_")
                    and isinstance(node.value, (ast.List, ast.Dict, ast.Set))
                ):
                    findings.append(
                        Finding(
                            agent="ast_visitor",
                            severity=Severity.MEDIUM,
                            category="global-mutable-state",
                            file=file_path,
                            line=node.lineno,
                            message=f"Mutable global variable '{target.id}'",
                            suggestion="Consider using a constant or encapsulating in a class",
                        )
                    )
    return findings


def check_perf_patterns(file_path: str) -> list[Finding]:
    """Check for common performance anti-patterns."""
    tree = _parse_file(file_path)
    if tree is None:
        return []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        # Check for list comprehension in `in` check (should use set)
        if isinstance(node, ast.Compare):
            for op, comparator in zip(node.ops, node.comparators, strict=False):
                if isinstance(op, ast.In) and isinstance(comparator, ast.ListComp):
                    findings.append(
                        Finding(
                            agent="ast_visitor",
                            severity=Severity.MEDIUM,
                            category="perf-pattern",
                            file=file_path,
                            line=node.lineno,
                            message="Membership test on list comprehension — use set",
                            suggestion="Convert to set comprehension for O(1) lookup",
                        )
                    )

        # Check for string concatenation in loop
        if isinstance(node, ast.For):
            for child in ast.walk(node):
                if (
                    isinstance(child, ast.AugAssign)
                    and isinstance(child.op, ast.Add)
                    and isinstance(child.value, (ast.Constant, ast.JoinedStr, ast.Name))
                ):
                    findings.append(
                        Finding(
                            agent="ast_visitor",
                            severity=Severity.LOW,
                            category="perf-pattern",
                            file=file_path,
                            line=child.lineno,
                            message="String concatenation in loop",
                            suggestion="Use list + join or io.StringIO",
                        )
                    )
    return findings


def check_race_conditions(file_path: str) -> list[Finding]:
    """Check for potential race condition patterns."""
    tree = _parse_file(file_path)
    if tree is None:
        return []

    findings: list[Finding] = []
    source = Path(file_path).read_text(encoding="utf-8")

    # Check for threading usage without locks
    has_threading = "import threading" in source or "from threading" in source
    has_lock = "Lock()" in source or "RLock()" in source

    if has_threading and not has_lock:
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "threading":
                findings.append(
                    Finding(
                        agent="ast_visitor",
                        severity=Severity.HIGH,
                        category="race-condition",
                        file=file_path,
                        line=node.lineno,
                        message="Threading used without Lock/RLock",
                        suggestion="Add synchronization primitives for shared state",
                    )
                )
    return findings


def check_circular_imports(file_path: str) -> list[Finding]:
    """Flag in-function imports that may indicate circular dependencies."""
    tree = _parse_file(file_path)
    if tree is None:
        return []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for child in ast.walk(node):
                if isinstance(child, (ast.Import, ast.ImportFrom)):
                    findings.append(
                        Finding(
                            agent="ast_visitor",
                            severity=Severity.LOW,
                            category="circular-import-risk",
                            file=file_path,
                            line=child.lineno,
                            message=(
                                f"Import inside function '{node.name}'"
                                f" — possible circular dependency"
                            ),
                            suggestion="Move to module level if not circular",
                        )
                    )
    return findings
