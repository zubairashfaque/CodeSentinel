"""Test Executor agent: runs generated tests with pytest (no LLM needed)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.runnables import RunnableConfig
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import ReviewState
from src.tools.pytest_runner import run_pytest


def create_test_executor_node(settings: ReviewSettings):
    """Create a test executor node (no LLM required)."""

    def test_executor_node(
        state: ReviewState, config: RunnableConfig | None = None
    ) -> dict[str, Any]:
        """Execute generated tests."""
        test_path = str(Path(state.repo_path) / "tests" / "generated" / "test_generated.py")

        try:
            results = run_pytest(
                test_path=test_path,
                repo_path=state.repo_path,
                randomly=False,
                coverage=True,
            )
        except Exception as e:
            logger.error("Test execution failed: {}", e)
            from src.graph.state import ExecutorResults

            results = ExecutorResults(output=f"Execution error: {e}")

        logger.info(
            "Test Executor: {} passed, {} failed, {} errors",
            results.passed,
            results.failed,
            results.errors,
        )
        return {"executor_results": results}

    return test_executor_node
