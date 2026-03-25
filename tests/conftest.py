"""Shared test fixtures for the PR review pipeline."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from src.graph.state import (
    AgentFindings,
    DiffContext,
    ExecutorResults,
    Finding,
    PRMetadata,
    ProjectConfig,
    ReviewState,
    Severity,
    TestDiagnosticReport,
    TestPlan,
    UnifiedTestAssessment,
)


@pytest.fixture
def sample_state() -> ReviewState:
    """A sample ReviewState with populated fields."""
    return ReviewState(
        pr_url="https://github.com/example/repo/pull/1",
        repo_path="/tmp/test_repo",
        metadata=PRMetadata(
            url="https://github.com/example/repo/pull/1",
            number=1,
            title="Add user authentication",
            author="testuser",
            source_branch="feature/auth",
            target_branch="main",
            loc_added=150,
            loc_removed=20,
            files_changed=["src/auth.py", "src/models.py", "tests/test_auth.py"],
        ),
        diff=DiffContext(
            raw_diff="--- a/src/auth.py\n+++ b/src/auth.py\n@@ -0,0 +1,50 @@\n+def login():\n+    pass",
            changed_files=[
                {"path": "src/auth.py", "language": "python"},
                {"path": "src/models.py", "language": "python"},
            ],
            file_contents={
                "src/auth.py": "def login(username, password):\n    return True\n",
                "src/models.py": "class User:\n    pass\n",
            },
        ),
        project_config=ProjectConfig(
            has_pyproject=True,
            has_precommit=False,
        ),
    )


@pytest.fixture
def sample_findings() -> list[Finding]:
    """Sample findings for testing."""
    return [
        Finding(
            agent="ruff",
            severity=Severity.MEDIUM,
            category="E501",
            file="src/auth.py",
            line=10,
            message="Line too long (120 > 100)",
            suggestion="Break into multiple lines",
        ),
        Finding(
            agent="bandit",
            severity=Severity.HIGH,
            category="B105",
            file="src/auth.py",
            line=5,
            message="Possible hardcoded password",
            suggestion="Use environment variable",
        ),
        Finding(
            agent="mypy",
            severity=Severity.MEDIUM,
            category="type-error",
            file="src/models.py",
            line=3,
            message="Missing return type annotation",
        ),
    ]


@pytest.fixture
def sample_agent_findings(sample_findings) -> dict[str, AgentFindings]:
    """Sample agent findings dict."""
    return {
        "style_formatting": AgentFindings(
            agent_name="style_formatting",
            findings=[sample_findings[0]],
            summary="1 style issue found",
            confidence=0.9,
        ),
        "security": AgentFindings(
            agent_name="security",
            findings=[sample_findings[1]],
            summary="1 security issue found",
            confidence=0.85,
        ),
    }


@pytest.fixture
def sample_executor_results() -> ExecutorResults:
    """Sample pytest execution results."""
    return ExecutorResults(
        passed=8,
        failed=2,
        errors=0,
        skipped=1,
        total=11,
        coverage_pct=75.5,
        output="PASSED test_login\nFAILED test_logout\n",
        test_file="/tmp/tests/test_generated.py",
    )


@pytest.fixture
def mock_llm():
    """A mock ChatOpenAI that returns predictable responses."""
    llm = MagicMock()
    llm.invoke.return_value = MagicMock(content="Mock LLM response")
    llm.with_structured_output.return_value = llm
    return llm


@pytest.fixture
def mock_subprocess():
    """Mock subprocess.run for tool tests."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="",
            stderr="",
        )
        yield mock_run
