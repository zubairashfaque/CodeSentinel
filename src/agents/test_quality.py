"""Test Quality Bridge agent: unifies test assessment from all sources."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import AgentFindings, ReviewState, UnifiedTestAssessment

TEST_QUALITY_SYSTEM_PROMPT = (
    """You are a test quality assessor. Given all review """
    """findings, test results, and test diagnostics, provide """
    """a unified quality assessment.

Evaluate:
1. Overall code quality score (0.0 to 1.0)
2. Test coverage adequacy
3. Key gaps and risks
4. Final recommendations

Be thorough but concise."""
)


def create_test_quality_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a test quality bridge node."""

    def test_quality_node(
        state: ReviewState, config: RunnableConfig | None = None
    ) -> dict[str, Any]:
        """Unified test and quality assessment."""
        # Gather all findings
        all_agent_names = list(state.agent_findings.keys())
        total_findings = sum(len(af.findings) for af in state.agent_findings.values())

        # Summarize agent results
        agent_summary = "\n".join(
            f"- {name}: {len(state.agent_findings[name].findings)} findings, "
            f"confidence={state.agent_findings[name].confidence:.2f}"
            for name in all_agent_names
        )

        # Test results summary
        test_summary = (
            f"Tests: {state.executor_results.passed} passed, "
            f"{state.executor_results.failed} failed, "
            f"Coverage: {state.executor_results.coverage_pct:.1f}%"
        )

        messages = [
            SystemMessage(content=TEST_QUALITY_SYSTEM_PROMPT),
            HumanMessage(
                content=f"Agent findings summary:\n{agent_summary}\n\n"
                f"{test_summary}\n\n"
                f"Test diagnostic: {state.test_diagnostic.summary}\n\n"
                f"Total findings: {total_findings}"
            ),
        ]

        structured_llm = llm.with_structured_output(UnifiedTestAssessment)
        try:
            assessment = structured_llm.invoke(messages, config=config)
        except Exception as e:
            logger.warning("Test quality LLM failed: {}", e)
            assessment = UnifiedTestAssessment(
                quality_score=0.5,
                gaps=["Assessment generation failed"],
            )

        # Also store as agent findings for synthesis
        agent_result = AgentFindings(
            agent_name="test_quality",
            findings=[],
            summary=f"Quality score: {assessment.quality_score:.2f}",
            confidence=assessment.quality_score,
        )

        logger.info("Test Quality: score={:.2f}", assessment.quality_score)
        return {
            "test_assessment": assessment,
            "agent_findings": {**state.agent_findings, "test_quality": agent_result},
        }

    return test_quality_node
