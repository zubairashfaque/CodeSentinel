"""Test Reporter agent: analyzes test results and creates diagnostic report."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import ReviewState, TestDiagnosticReport

TEST_REPORTER_SYSTEM_PROMPT = (
    """You are a test results analyst. Given pytest """
    """execution results, provide:
1. A summary of pass/fail rates
2. Analysis of any failures (root cause, pattern)
3. Recommendations for improving test quality

Be specific and actionable."""
)


def create_test_reporter_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a test reporter node."""

    def test_reporter_node(
        state: ReviewState, config: RunnableConfig | None = None
    ) -> dict[str, Any]:
        """Analyze test execution results."""
        results = state.executor_results

        results_text = (
            f"Passed: {results.passed}, Failed: {results.failed}, "
            f"Errors: {results.errors}, Skipped: {results.skipped}\n"
            f"Coverage: {results.coverage_pct:.1f}%\n\n"
            f"Output:\n{results.output[:3000]}"
        )

        messages = [
            SystemMessage(content=TEST_REPORTER_SYSTEM_PROMPT),
            HumanMessage(content=f"Test Results:\n{results_text}"),
        ]

        structured_llm = llm.with_structured_output(TestDiagnosticReport)
        try:
            report = structured_llm.invoke(messages, config=config)
        except Exception as e:
            logger.warning("Test reporter LLM failed: {}", e)
            report = TestDiagnosticReport(
                summary=f"Test execution: {results.passed} passed, {results.failed} failed"
            )

        logger.info("Test Reporter: report generated")
        return {"test_diagnostic": report}

    return test_reporter_node
