"""Tests for the review synthesis agent."""

from unittest.mock import MagicMock

from src.agents.review_synthesis import create_review_synthesis_node
from src.graph.state import (
    AgentFindings,
    Finding,
    ReviewState,
    Severity,
    UnifiedTestAssessment,
    Verdict,
)


class TestReviewSynthesisNode:
    def test_approve_no_findings(self, mock_llm):
        state = ReviewState(
            agent_findings={},
            test_assessment=UnifiedTestAssessment(quality_score=0.8),
        )
        node = create_review_synthesis_node(mock_llm, MagicMock())
        result = node(state)

        assert "final_report" in result
        assert result["final_report"].verdict == Verdict.APPROVE

    def test_request_changes_with_high_findings(self, mock_llm):
        state = ReviewState(
            agent_findings={
                "security": AgentFindings(
                    agent_name="security",
                    findings=[
                        Finding(agent="bandit", severity=Severity.HIGH, message="vuln")
                    ],
                    summary="1 high issue",
                )
            },
            test_assessment=UnifiedTestAssessment(quality_score=0.6),
        )
        node = create_review_synthesis_node(mock_llm, MagicMock())
        result = node(state)

        assert result["final_report"].verdict == Verdict.REQUEST_CHANGES

    def test_escalate_with_escalations(self, mock_llm):
        from src.graph.state import Escalation

        state = ReviewState(
            agent_findings={},
            escalations=[Escalation(agent="test", reason="low confidence")],
            test_assessment=UnifiedTestAssessment(quality_score=0.3),
        )
        node = create_review_synthesis_node(mock_llm, MagicMock())
        result = node(state)

        assert result["final_report"].verdict == Verdict.ESCALATE
