"""Tests for the routing functions."""

from src.graph.routing import (
    route_after_intake,
    route_after_quality,
    route_after_test_gen,
)
from src.graph.state import (
    ExecutorResults,
    PRMetadata,
    ReviewState,
    UnifiedTestAssessment,
)


class TestRouteAfterIntake:
    def test_draft_pr_short_circuits(self):
        state = ReviewState(
            metadata=PRMetadata(is_draft=True, loc_added=10, loc_removed=5)
        )
        assert route_after_intake(state) == "short_circuit"

    def test_high_loc_short_circuits(self):
        state = ReviewState(
            metadata=PRMetadata(loc_added=300, loc_removed=200)
        )
        assert route_after_intake(state) == "short_circuit"

    def test_normal_pr_continues(self):
        state = ReviewState(
            metadata=PRMetadata(loc_added=100, loc_removed=50)
        )
        assert route_after_intake(state) == "continue"

    def test_boundary_loc_continues(self):
        state = ReviewState(
            metadata=PRMetadata(loc_added=200, loc_removed=200)
        )
        assert route_after_intake(state) == "continue"


class TestRouteAfterTestGen:
    def test_syntax_error_retries(self):
        state = ReviewState(
            executor_results=ExecutorResults(syntax_error=True),
            test_gen_retries=0,
        )
        assert route_after_test_gen(state) == "retry"

    def test_max_retries_exceeded(self):
        state = ReviewState(
            executor_results=ExecutorResults(syntax_error=True),
            test_gen_retries=2,
        )
        assert route_after_test_gen(state) == "execute"

    def test_no_syntax_error_executes(self):
        state = ReviewState(
            executor_results=ExecutorResults(syntax_error=False),
            test_gen_retries=0,
        )
        assert route_after_test_gen(state) == "execute"


class TestRouteAfterQuality:
    def test_low_confidence_escalates(self):
        state = ReviewState(
            test_assessment=UnifiedTestAssessment(quality_score=0.3)
        )
        assert route_after_quality(state) == "escalate"

    def test_adequate_confidence_synthesizes(self):
        state = ReviewState(
            test_assessment=UnifiedTestAssessment(quality_score=0.7)
        )
        assert route_after_quality(state) == "synthesize"

    def test_boundary_confidence_synthesizes(self):
        state = ReviewState(
            test_assessment=UnifiedTestAssessment(quality_score=0.4)
        )
        assert route_after_quality(state) == "synthesize"
