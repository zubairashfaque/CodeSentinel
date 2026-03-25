"""Live DAG visualization using Graphviz for the review pipeline."""

from __future__ import annotations

import streamlit as st

from src.streamlit_app.components.styles import STATUS_COLORS

# Display names for nodes
NODE_LABELS = {
    "pr_intake": "PR Intake",
    "style_formatting": "Style &\nFormatting",
    "docs_types": "Docs &\nTypes",
    "static_analysis": "Static\nAnalysis",
    "security": "Security",
    "performance": "Performance",
    "architecture": "Architecture",
    "test_planner": "Test\nPlanner",
    "test_generator": "Test\nGenerator",
    "test_executor": "Test\nExecutor",
    "test_reporter": "Test\nReporter",
    "test_quality": "Test\nQuality",
    "review_synthesis": "Review\nSynthesis",
}

# All nodes in the pipeline
ALL_NODES = list(NODE_LABELS.keys())

# Edges in the graph
EDGES = [
    ("pr_intake", "style_formatting"),
    ("pr_intake", "docs_types"),
    ("pr_intake", "static_analysis"),
    ("pr_intake", "security"),
    ("pr_intake", "performance"),
    ("pr_intake", "architecture"),
    ("pr_intake", "test_planner"),
    ("test_planner", "test_generator"),
    ("test_generator", "test_executor"),
    ("test_executor", "test_reporter"),
    ("style_formatting", "test_quality"),
    ("docs_types", "test_quality"),
    ("static_analysis", "test_quality"),
    ("security", "test_quality"),
    ("performance", "test_quality"),
    ("architecture", "test_quality"),
    ("test_reporter", "test_quality"),
    ("test_quality", "review_synthesis"),
]


def _status_attrs(status: str) -> dict[str, str]:
    """Return Graphviz node attributes for a given status."""
    color = STATUS_COLORS.get(status, STATUS_COLORS["inactive"])
    attrs = {
        "fillcolor": color,
        "fontcolor": "white",
        "style": "filled,rounded",
        "penwidth": "1.5",
    }
    if status == "running":
        attrs["penwidth"] = "3"
        attrs["color"] = "#93C5FD"  # lighter blue border
    elif status == "inactive":
        attrs["fontcolor"] = "#A0A0A0"
    return attrs


def render_dag(node_status: dict[str, str]):
    """Render the DAG with live status colors.

    Args:
        node_status: Mapping of node name to status string.
    """
    lines = [
        "digraph G {",
        '    rankdir=LR;',
        '    bgcolor="transparent";',
        '    node [shape=box, fontname="Helvetica", fontsize=10, margin="0.2,0.1"];',
        '    edge [color="#888888", arrowsize=0.7];',
        "",
    ]

    # Rank groupings for layout
    lines.append("    // Rank groups")
    lines.append('    { rank=same; pr_intake; }')
    fan_out = "style_formatting docs_types static_analysis security performance architecture test_planner"
    lines.append(f'    {{ rank=same; {fan_out}; }}')
    lines.append('    { rank=same; test_generator; }')
    lines.append('    { rank=same; test_executor; }')
    lines.append('    { rank=same; test_reporter; }')
    lines.append('    { rank=same; test_quality; }')
    lines.append('    { rank=same; review_synthesis; }')
    lines.append("")

    # Nodes
    for node_name, label in NODE_LABELS.items():
        status = node_status.get(node_name, "inactive")
        attrs = _status_attrs(status)
        attr_str = ", ".join(f'{k}="{v}"' for k, v in attrs.items())
        escaped_label = label.replace("\n", "\\n")
        lines.append(f'    {node_name} [label="{escaped_label}", {attr_str}];')

    lines.append("")

    # Edges
    for src, dst in EDGES:
        lines.append(f"    {src} -> {dst};")

    lines.append("}")

    dot_source = "\n".join(lines)
    st.graphviz_chart(dot_source, width="stretch")

    # Legend
    legend_html = '<div class="dag-legend">'
    legend_items = [
        ("inactive", "Inactive"),
        ("running", "Running"),
        ("done_clean", "Done (Clean)"),
        ("done_findings", "Done (Findings)"),
        ("error", "Error"),
    ]
    for status, label in legend_items:
        color = STATUS_COLORS[status]
        legend_html += (
            f'<div class="dag-legend-item">'
            f'<span class="status-dot status-{status}"></span>'
            f'{label}</div>'
        )
    legend_html += "</div>"
    st.markdown(legend_html, unsafe_allow_html=True)
