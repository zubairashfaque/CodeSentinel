"""Streamlit UI for the CodeSentinel system with live DAG and streaming."""

from __future__ import annotations

import streamlit as st
from loguru import logger

from src.config.settings import get_settings
from src.graph.builder import build_graph
from src.graph.state import AgentFindings, ReviewState
from src.observability import configure_observability, get_callbacks
from src.streamlit_app.components.agent_cards import AGENT_DISPLAY_NAMES, render_agent_card
from src.streamlit_app.components.dag_view import ALL_NODES, render_dag
from src.streamlit_app.components.report_view import render_final_report
from src.streamlit_app.components.styles import STATUS_COLORS, inject_custom_css

st.set_page_config(
    page_title="CodeSentinel",
    page_icon="🔍",
    layout="wide",
)

# Nodes that fan out after pr_intake
FAN_OUT_NODES = [
    "style_formatting",
    "docs_types",
    "static_analysis",
    "security",
    "performance",
    "architecture",
    "test_planner",
]

# Sequential test pipeline (each triggers the next)
TEST_PIPELINE_SEQUENCE = {
    "test_planner": "test_generator",
    "test_generator": "test_executor",
    "test_executor": "test_reporter",
}

# Nodes that feed into test_quality (convergence)
CONVERGENCE_INPUTS = {
    "style_formatting",
    "docs_types",
    "static_analysis",
    "security",
    "performance",
    "architecture",
    "test_reporter",
}


def _update_node_status(
    node_name: str,
    node_output: dict,
    node_status: dict[str, str],
    seen_agent_keys: set[str],
) -> str | None:
    """Update node_status dict after a node completes. Returns new agent key if any.

    Args:
        node_name: Name of the completed node.
        node_output: The state update dict from this node.
        node_status: Mutable dict tracking status of all nodes.
        seen_agent_keys: Mutable set of agent keys already displayed.

    Returns:
        New agent key if this node produced new agent_findings, else None.
    """
    # Determine if this node produced findings
    new_agent_key = None
    agent_findings = node_output.get("agent_findings", {})
    if agent_findings:
        new_keys = set(agent_findings.keys()) - seen_agent_keys
        if new_keys:
            new_agent_key = new_keys.pop()
            seen_agent_keys.add(new_agent_key)

    # Determine done status
    has_findings = False
    if agent_findings:
        for key, af in agent_findings.items():
            if isinstance(af, AgentFindings) and af.findings:
                has_findings = True
                break
            elif isinstance(af, dict) and af.get("findings"):
                has_findings = True
                break

    node_status[node_name] = "done_findings" if has_findings else "done_clean"

    # Trigger downstream nodes
    if node_name == "pr_intake":
        # Check if it was a short circuit
        if node_output.get("workflow", {}) and getattr(
            node_output.get("workflow"), "short_circuited", False
        ):
            node_status["review_synthesis"] = "running"
        else:
            for fan_node in FAN_OUT_NODES:
                node_status[fan_node] = "running"

    elif node_name in TEST_PIPELINE_SEQUENCE:
        next_node = TEST_PIPELINE_SEQUENCE[node_name]
        node_status[next_node] = "running"

    # Check convergence: if all convergence inputs are done, mark test_quality running
    if node_name in CONVERGENCE_INPUTS:
        all_done = all(
            node_status.get(n, "inactive").startswith("done") for n in CONVERGENCE_INPUTS
        )
        if all_done:
            node_status["test_quality"] = "running"

    if node_name == "test_quality":
        node_status["review_synthesis"] = "running"

    return new_agent_key


def _render_sidebar_static():
    """Render the static sidebar elements (called once)."""
    with st.sidebar:
        st.header("Configuration")
        st.selectbox("Review Mode", ["Default", "Strict"], key="review_mode")
        st.divider()


def _render_sidebar_status(node_status: dict[str, str]):
    """Render the dynamic agent status list in the sidebar.

    Uses an st.empty() placeholder so it can be re-rendered during streaming.
    """
    # Build all status HTML in one block to avoid widget duplication
    lines = ['<div style="font-size: 0.9rem;">']
    lines.append("<strong>Agent Status:</strong><br/>")
    for node in ALL_NODES:
        status = node_status.get(node, "inactive")
        display = AGENT_DISPLAY_NAMES.get(node, node.replace("_", " ").title())
        status_label = {
            "inactive": "Waiting",
            "running": "Running...",
            "done_clean": "Done",
            "done_findings": "Findings",
            "error": "Error",
        }.get(status, status)
        lines.append(
            f'<span class="status-dot status-{status}"></span>'
            f'<strong>{display}</strong> — <small>{status_label}</small><br/>'
        )
    lines.append("<hr/>")
    lines.append("<small><strong>Legend:</strong></small><br/>")
    for status, label in [
        ("inactive", "Waiting"),
        ("running", "Running"),
        ("done_clean", "Clean"),
        ("done_findings", "Has findings"),
        ("error", "Error"),
    ]:
        lines.append(
            f'<span class="status-dot status-{status}"></span> <small>{label}</small><br/>'
        )
    lines.append("</div>")
    st.markdown("".join(lines), unsafe_allow_html=True)


def main():
    inject_custom_css()

    st.title("CodeSentinel")
    st.markdown("*AI-powered code review with live progress tracking*")

    # Input section
    col1, col2 = st.columns(2)
    with col1:
        repo_path = st.text_input(
            "Local Repository Path",
            placeholder="/path/to/your/repo",
        )
    with col2:
        pr_url = st.text_input(
            "GitHub PR URL",
            placeholder="https://github.com/owner/repo/pull/123",
        )

    # Initialize sidebar (static elements once, dynamic status via placeholder)
    _render_sidebar_static()
    node_status = {n: "inactive" for n in ALL_NODES}
    sidebar_placeholder = st.sidebar.empty()
    with sidebar_placeholder:
        _render_sidebar_status(node_status)

    if st.button("Start Review", type="primary", use_container_width=True):
        if not repo_path and not pr_url:
            st.error("Please provide either a local repo path or a GitHub PR URL.")
            return

        try:
            settings = get_settings()
            obs_manager = configure_observability(settings)
            graph = build_graph(settings, obs_manager)

            initial_state = ReviewState(
                repo_path=repo_path or "",
                pr_url=pr_url or "",
            )

            config = {"callbacks": get_callbacks(obs_manager)}

            # Pre-create UI placeholders
            dag_placeholder = st.empty()
            progress_placeholder = st.empty()
            status_text = st.empty()
            cards_container = st.container()
            report_container = st.container()

            # Tracking state
            node_status = {n: "inactive" for n in ALL_NODES}
            node_status["pr_intake"] = "running"
            seen_agent_keys: set[str] = set()
            all_agent_results: dict[str, AgentFindings] = {}
            completed_count = 0
            total_nodes = len(ALL_NODES)
            final_report = None

            # Render initial DAG
            with dag_placeholder:
                render_dag(node_status)
            with progress_placeholder:
                st.progress(0.0, text="Starting review...")

            # --- Streaming Loop ---
            for event in graph.stream(initial_state, config=config):
                node_name = list(event.keys())[0]
                node_output = event[node_name]

                # Handle errors
                if isinstance(node_output, dict) and node_output.get("errors"):
                    node_status[node_name] = "error"
                else:
                    new_agent_key = _update_node_status(
                        node_name, node_output, node_status, seen_agent_keys
                    )

                completed_count += 1

                # Collect agent findings
                agent_findings = (
                    node_output.get("agent_findings", {})
                    if isinstance(node_output, dict)
                    else {}
                )
                for key, af in agent_findings.items():
                    if isinstance(af, AgentFindings):
                        all_agent_results[key] = af

                # Capture final report
                if isinstance(node_output, dict) and "final_report" in node_output:
                    final_report = node_output["final_report"]

                # Re-render DAG
                with dag_placeholder:
                    render_dag(node_status)

                # Show agent card for new findings
                if agent_findings:
                    for key, af in agent_findings.items():
                        if isinstance(af, AgentFindings) and key in seen_agent_keys:
                            with cards_container:
                                render_agent_card(key, af)

                # Update progress
                progress_pct = min(completed_count / total_nodes, 1.0)
                display_name = AGENT_DISPLAY_NAMES.get(
                    node_name, node_name.replace("_", " ").title()
                )
                with progress_placeholder:
                    st.progress(progress_pct, text=f"Completed: {display_name}")

                with status_text:
                    st.caption(
                        f"{completed_count}/{total_nodes} nodes completed"
                    )

                # Update sidebar status
                with sidebar_placeholder:
                    _render_sidebar_status(node_status)

            # --- Final Report ---
            with progress_placeholder:
                st.progress(1.0, text="Review complete!")

            with status_text:
                st.success("All agents completed successfully.")

            with report_container:
                st.divider()
                st.header("Final Report")
                if final_report:
                    render_final_report(final_report, all_agent_results)
                else:
                    st.warning("No final report was generated.")

        except Exception as e:
            st.error(f"Review failed: {e}")
            logger.error("Review failed: {}", e)


if __name__ == "__main__":
    main()
