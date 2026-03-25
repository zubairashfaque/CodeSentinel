"""Tests for AST visitor tools."""

import tempfile
from pathlib import Path

from src.graph.state import Severity
from src.tools.ast_visitors import (
    check_docstrings,
    check_function_length,
    check_global_mutable_state,
)


def _write_temp_py(content: str) -> str:
    """Write content to a temporary Python file and return path."""
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    f.write(content)
    f.close()
    return f.name


class TestCheckFunctionLength:
    def test_short_function_no_finding(self):
        code = "def short():\n    return 1\n"
        path = _write_temp_py(code)
        findings = check_function_length(path, max_lines=10)
        assert findings == []

    def test_long_function_found(self):
        lines = ["def long_func():"] + [f"    x = {i}" for i in range(60)]
        code = "\n".join(lines) + "\n"
        path = _write_temp_py(code)
        findings = check_function_length(path, max_lines=50)
        assert len(findings) == 1
        assert findings[0].category == "function-length"

    def test_invalid_file(self):
        findings = check_function_length("/nonexistent/file.py")
        assert findings == []


class TestCheckDocstrings:
    def test_missing_docstring(self):
        code = "def public_func():\n    return 1\n"
        path = _write_temp_py(code)
        findings = check_docstrings(path)
        assert len(findings) == 1
        assert "missing docstring" in findings[0].message.lower()

    def test_has_docstring(self):
        code = 'def public_func():\n    """Does something."""\n    return 1\n'
        path = _write_temp_py(code)
        findings = check_docstrings(path)
        assert findings == []

    def test_private_func_ignored(self):
        code = "def _private():\n    return 1\n"
        path = _write_temp_py(code)
        findings = check_docstrings(path)
        assert findings == []


class TestCheckGlobalMutableState:
    def test_mutable_global_found(self):
        code = "config = {}\ndata = []\n"
        path = _write_temp_py(code)
        findings = check_global_mutable_state(path)
        assert len(findings) == 2

    def test_constant_not_flagged(self):
        code = "MAX_SIZE = 100\nNAME = 'test'\n"
        path = _write_temp_py(code)
        findings = check_global_mutable_state(path)
        assert findings == []

    def test_private_global_ignored(self):
        code = "_cache = {}\n"
        path = _write_temp_py(code)
        findings = check_global_mutable_state(path)
        assert findings == []
