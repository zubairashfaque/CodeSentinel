"""Test Planner agent: creates a test plan for the PR changes."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import ReviewState, TestPlan

TEST_PLANNER_SYSTEM_PROMPT = (
    """You are a test planning expert. Given the PR diff """
    """and changed files, create a comprehensive test plan.

For each test case, specify:
1. A descriptive name
2. What it tests and why
3. The target function/method
4. Test type: unit, integration, or edge_case

Focus on:
- Core logic paths (happy path + error paths)
- Edge cases and boundary conditions
- Integration points between changed components
- Regression coverage for modified behavior"""
)


def create_test_planner_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a test planner node."""

    def test_planner_node(
        state: ReviewState, config: RunnableConfig | None = None
    ) -> dict[str, Any]:
        """Create a test plan based on PR changes."""
        changed_files = state.metadata.files_changed
        code_snippets = ""
        for f in changed_files[:5]:
            content = state.diff.file_contents.get(f, "")
            if content:
                code_snippets += f"\n--- {f} ---\n{content[:3000]}\n"

        messages = [
            SystemMessage(content=TEST_PLANNER_SYSTEM_PROMPT),
            HumanMessage(content=f"Changed files: {changed_files}\n\nCode:\n{code_snippets}"),
        ]

        structured_llm = llm.with_structured_output(TestPlan)
        try:
            plan = structured_llm.invoke(messages, config=config)
        except Exception as e:
            logger.warning("Test planner LLM failed: {}", e)
            plan = TestPlan(rationale=f"Auto-plan failed: {e}")

        logger.info("Test Planner: {} test cases planned", len(plan.test_cases))
        return {"test_plan": plan}

    return test_planner_node
