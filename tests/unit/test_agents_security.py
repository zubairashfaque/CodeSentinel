"""Tests for the security agent."""

from unittest.mock import MagicMock, patch

from src.agents.security import create_security_node
from src.graph.state import Finding, ReviewState, Severity


class TestSecurityNode:
    @patch("src.agents.security.run_pip_audit")
    @patch("src.agents.security.run_bandit")
    def test_no_findings(self, mock_bandit, mock_pip, mock_llm, sample_state):
        mock_bandit.return_value = []
        mock_pip.return_value = []

        node = create_security_node(mock_llm, MagicMock())
        result = node(sample_state)

        assert "agent_findings" in result
        af = result["agent_findings"]["security"]
        assert af.findings == []

    @patch("src.agents.security.run_pip_audit")
    @patch("src.agents.security.run_bandit")
    def test_with_findings(self, mock_bandit, mock_pip, mock_llm, sample_state):
        mock_bandit.return_value = [
            Finding(agent="bandit", severity=Severity.HIGH, message="SQL injection")
        ]
        mock_pip.return_value = []

        node = create_security_node(mock_llm, MagicMock())
        result = node(sample_state)

        af = result["agent_findings"]["security"]
        assert len(af.findings) == 1
