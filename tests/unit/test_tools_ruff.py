"""Tests for the ruff runner tool."""

import json
from unittest.mock import MagicMock, patch

from src.graph.state import Severity
from src.tools.ruff_runner import run_ruff, _map_severity


class TestMapSeverity:
    def test_error_rules(self):
        assert _map_severity("E501") == Severity.MEDIUM
        assert _map_severity("W001") == Severity.LOW
        assert _map_severity("F401") == Severity.HIGH

    def test_bug_rules(self):
        assert _map_severity("B001") == Severity.HIGH
        assert _map_severity("S101") == Severity.HIGH

    def test_unknown_rules(self):
        assert _map_severity("UNKNOWN") == Severity.INFO


class TestRunRuff:
    def test_no_violations(self, mock_subprocess):
        mock_subprocess.return_value.stdout = "[]"
        findings = run_ruff("/tmp/repo")
        assert findings == []

    def test_with_violations(self, mock_subprocess):
        violations = [
            {
                "code": "E501",
                "filename": "test.py",
                "location": {"row": 10},
                "message": "Line too long",
                "fix": None,
            }
        ]
        mock_subprocess.return_value.stdout = json.dumps(violations)
        findings = run_ruff("/tmp/repo")
        assert len(findings) == 1
        assert findings[0].category == "E501"
        assert findings[0].line == 10

    def test_with_rules_filter(self, mock_subprocess):
        mock_subprocess.return_value.stdout = "[]"
        run_ruff("/tmp/repo", rules=["E", "W"])
        cmd = mock_subprocess.call_args[0][0]
        assert "--select" in cmd
        assert "E,W" in cmd

    def test_json_parse_error(self, mock_subprocess):
        mock_subprocess.return_value.stdout = "not json"
        findings = run_ruff("/tmp/repo")
        assert findings == []
