"""Build the LangGraph state machine for the PR review pipeline."""

from __future__ import annotations

from langgraph.graph import END, StateGraph
from loguru import logger

from src.agents.architecture import create_architecture_node
from src.agents.docs_types import create_docs_types_node
from src.agents.performance import create_performance_node
from src.agents.pr_intake import create_pr_intake_node
from src.agents.review_synthesis import create_review_synthesis_node
from src.agents.security import create_security_node
from src.agents.static_analysis import create_static_analysis_node
from src.agents.style_formatting import create_style_formatting_node
from src.agents.test_executor import create_test_executor_node
from src.agents.test_generator import create_test_generator_node
from src.agents.test_planner import create_test_planner_node
from src.agents.test_quality import create_test_quality_node
from src.agents.test_reporter import create_test_reporter_node
from src.config.settings import Settings
from src.graph.routing import route_after_intake, route_after_quality, route_after_test_gen
from src.graph.state import ReviewState
from src.observability import ObservabilityManager, create_llm
from src.observability.tracing import trace_node


def build_graph(
    settings: Settings,
    obs_manager: ObservabilityManager | None = None,
):
    """Build and compile the full review state graph.

    Args:
        settings: Application settings.
        obs_manager: Observability manager (optional).

    Returns:
        Compiled LangGraph StateGraph.
    """
    if obs_manager is None:
        obs_manager = ObservabilityManager()

    review = settings.review

    # Create LLMs for agents that need one
    intake_llm = create_llm(settings, obs_manager, node_name="pr_intake")
    style_llm = create_llm(settings, obs_manager, node_name="style_formatting")
    docs_llm = create_llm(settings, obs_manager, node_name="docs_types")
    static_llm = create_llm(settings, obs_manager, node_name="static_analysis")
    security_llm = create_llm(settings, obs_manager, node_name="security")
    perf_llm = create_llm(settings, obs_manager, node_name="performance")
    arch_llm = create_llm(settings, obs_manager, node_name="architecture")
    test_plan_llm = create_llm(settings, obs_manager, node_name="test_planner")
    test_gen_llm = create_llm(settings, obs_manager, node_name="test_generator")
    test_report_llm = create_llm(settings, obs_manager, node_name="test_reporter")
    quality_llm = create_llm(settings, obs_manager, node_name="test_quality")
    synthesis_llm = create_llm(settings, obs_manager, node_name="review_synthesis")

    # Create node functions with tracing
    pr_intake = trace_node("pr_intake")(create_pr_intake_node(intake_llm, review))
    style_formatting = trace_node("style_formatting")(
        create_style_formatting_node(style_llm, review)
    )
    docs_types = trace_node("docs_types")(create_docs_types_node(docs_llm, review))
    static_analysis = trace_node("static_analysis")(create_static_analysis_node(static_llm, review))
    security = trace_node("security")(create_security_node(security_llm, review))
    performance = trace_node("performance")(create_performance_node(perf_llm, review))
    architecture = trace_node("architecture")(create_architecture_node(arch_llm, review))
    test_planner = trace_node("test_planner")(create_test_planner_node(test_plan_llm, review))
    test_generator = trace_node("test_generator")(create_test_generator_node(test_gen_llm, review))
    test_executor = trace_node("test_executor")(create_test_executor_node(review))
    test_reporter = trace_node("test_reporter")(create_test_reporter_node(test_report_llm, review))
    test_quality = trace_node("test_quality")(create_test_quality_node(quality_llm, review))
    review_synthesis = trace_node("review_synthesis")(
        create_review_synthesis_node(synthesis_llm, review)
    )

    # Build graph
    graph = StateGraph(ReviewState)

    # Add all nodes
    graph.add_node("pr_intake", pr_intake)
    graph.add_node("style_formatting", style_formatting)
    graph.add_node("docs_types", docs_types)
    graph.add_node("static_analysis", static_analysis)
    graph.add_node("security", security)
    graph.add_node("performance", performance)
    graph.add_node("architecture", architecture)
    graph.add_node("test_planner", test_planner)
    graph.add_node("test_generator", test_generator)
    graph.add_node("test_executor", test_executor)
    graph.add_node("test_reporter", test_reporter)
    graph.add_node("test_quality", test_quality)
    graph.add_node("review_synthesis", review_synthesis)

    # Entry point
    graph.set_entry_point("pr_intake")

    # Conditional edge after intake: short-circuit or continue
    graph.add_conditional_edges(
        "pr_intake",
        route_after_intake,
        {
            "short_circuit": "review_synthesis",
            "continue": "style_formatting",
        },
    )

    # Fan-out: Track A — 6 parallel analysis agents
    # After style_formatting, also fan out to other 5 agents
    # LangGraph handles parallel via multiple edges from the "continue" path
    # We use a fan-out node pattern: all 6 + test_planner start from pr_intake "continue"
    # Re-wire: pr_intake "continue" should fan out to all 7 targets
    # But LangGraph conditional_edges only maps to one target per key.
    # So we use a pass-through fan-out approach:
    # pr_intake -> continue -> all 7 nodes in parallel

    # Override the conditional edges to fan out properly
    # Remove the simple conditional and use a proper fan-out
    graph._edges = {}  # Reset edges to rebuild
    graph._conditional_edges = {}

    graph.set_entry_point("pr_intake")

    # After intake: short circuit goes to synthesis, continue fans out
    def _fan_out_after_intake(state: ReviewState) -> list[str]:
        """Fan out to parallel agents or short-circuit."""
        result = route_after_intake(state)
        if result == "short_circuit":
            return ["review_synthesis"]
        return [
            "style_formatting",
            "docs_types",
            "static_analysis",
            "security",
            "performance",
            "architecture",
            "test_planner",
        ]

    graph.add_conditional_edges(
        "pr_intake",
        _fan_out_after_intake,
        [
            "style_formatting",
            "docs_types",
            "static_analysis",
            "security",
            "performance",
            "architecture",
            "test_planner",
            "review_synthesis",
        ],
    )

    # Track B: test pipeline (sequential)
    graph.add_edge("test_planner", "test_generator")

    # Conditional after test generator: retry or execute
    graph.add_conditional_edges(
        "test_generator",
        route_after_test_gen,
        {
            "retry": "test_generator",
            "execute": "test_executor",
        },
    )

    graph.add_edge("test_executor", "test_reporter")

    # All 7 paths converge at test_quality
    # Track A (6 agents) + test_reporter all feed into test_quality
    graph.add_edge("style_formatting", "test_quality")
    graph.add_edge("docs_types", "test_quality")
    graph.add_edge("static_analysis", "test_quality")
    graph.add_edge("security", "test_quality")
    graph.add_edge("performance", "test_quality")
    graph.add_edge("architecture", "test_quality")
    graph.add_edge("test_reporter", "test_quality")

    # After test_quality: escalate or synthesize
    graph.add_conditional_edges(
        "test_quality",
        route_after_quality,
        {
            "escalate": "review_synthesis",
            "synthesize": "review_synthesis",
        },
    )

    # Review synthesis -> END
    graph.add_edge("review_synthesis", END)

    logger.info("Graph built with 13 nodes")
    return graph.compile()
