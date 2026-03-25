"""Tests for the style & formatting agent."""

from unittest.mock import MagicMock, patch

from src.agents.style_formatting import create_style_formatting_node
from src.graph.state import Finding, ReviewState, Severity


class TestStyleFormattingNode:
    @patch("src.agents.style_formatting.check_black")
    @patch("src.agents.style_formatting.run_ruff")
    def test_no_findings(self, mock_ruff, mock_black, mock_llm, sample_state):
        mock_ruff.return_value = []
        mock_black.return_value = []

        node = create_style_formatting_node(mock_llm, MagicMock())
        result = node(sample_state)

        assert "agent_findings" in result
        assert "style_formatting" in result["agent_findings"]
        assert result["agent_findings"]["style_formatting"].findings == []

    @patch("src.agents.style_formatting.check_black")
    @patch("src.agents.style_formatting.run_ruff")
    def test_with_findings(self, mock_ruff, mock_black, mock_llm, sample_state):
        mock_ruff.return_value = [
            Finding(agent="ruff", severity=Severity.MEDIUM, message="test issue")
        ]
        mock_black.return_value = []

        node = create_style_formatting_node(mock_llm, MagicMock())
        result = node(sample_state)

        af = result["agent_findings"]["style_formatting"]
        assert len(af.findings) == 1
        assert af.agent_name == "style_formatting"
