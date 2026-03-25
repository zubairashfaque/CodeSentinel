"""Conditional routing functions for the LangGraph review DAG."""

from __future__ import annotations

from loguru import logger

from src.graph.state import ReviewState


def route_after_intake(state: ReviewState) -> str:
    """Route after PR intake: short-circuit if LOC > max or draft PR."""
    total_loc = state.metadata.loc_added + state.metadata.loc_removed

    if state.metadata.is_draft:
        logger.info("Short-circuit: draft PR")
        return "short_circuit"

    if total_loc > 400:
        logger.info("Short-circuit: LOC {} exceeds threshold", total_loc)
        return "short_circuit"

    return "continue"


def route_after_test_gen(state: ReviewState) -> str:
    """Route after test generation: retry if syntax errors (max 2 retries)."""
    if state.executor_results.syntax_error and state.test_gen_retries < 2:
        logger.info(
            "Retrying test generation (attempt {})",
            state.test_gen_retries + 1,
        )
        return "retry"
    return "execute"


def route_after_quality(state: ReviewState) -> str:
    """Route after test quality: escalate if confidence too low."""
    if state.test_assessment.quality_score < 0.4:
        logger.info(
            "Escalating: quality score {:.2f} below threshold",
            state.test_assessment.quality_score,
        )
        return "escalate"
    return "synthesize"
