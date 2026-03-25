"""Per-agent result cards displayed during streaming."""

from __future__ import annotations

import streamlit as st

from src.graph.state import AgentFindings
from src.streamlit_app.components.styles import SEVERITY_COLORS

# Friendly display names for agents
AGENT_DISPLAY_NAMES = {
    "style_formatting": "Style & Formatting",
    "docs_types": "Docs & Types",
    "static_analysis": "Static Analysis",
    "security": "Security",
    "performance": "Performance",
    "architecture": "Architecture",
    "test_planner": "Test Planner",
    "test_generator": "Test Generator",
    "test_executor": "Test Executor",
    "test_reporter": "Test Reporter",
    "test_quality": "Test Quality Bridge",
    "review_synthesis": "Review Synthesis",
    "pr_intake": "PR Intake",
}

# Severity order for determining max severity
_SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def _max_severity(findings_obj: AgentFindings) -> str:
    """Return the highest severity among findings, or 'info' if none."""
    if not findings_obj.findings:
        return "info"
    return min(
        (f.severity.value for f in findings_obj.findings),
        key=lambda s: _SEVERITY_ORDER.get(s, 99),
    )


def _severity_badge(severity: str) -> str:
    """Return HTML for a severity badge."""
    return f'<span class="severity-badge severity-{severity}">{severity}</span>'


def render_agent_card(agent_key: str, agent_findings: AgentFindings):
    """Render a card for a single agent's results.

    Args:
        agent_key: The agent identifier (e.g. 'security').
        agent_findings: The AgentFindings object for this agent.
    """
    display_name = AGENT_DISPLAY_NAMES.get(agent_key, agent_key.replace("_", " ").title())
    finding_count = len(agent_findings.findings)
    confidence = agent_findings.confidence
    max_sev = _max_severity(agent_findings)

    # Header with count badge
    if finding_count == 0:
        header = f"{display_name} &mdash; <span class='all-clear'>All Clear</span>"
    else:
        badge = _severity_badge(max_sev)
        header = f"{display_name} &mdash; {finding_count} finding{'s' if finding_count != 1 else ''} {badge}"

    # Determine expansion state: expand if has critical/high
    expanded = max_sev in ("critical", "high") if finding_count > 0 else False

    with st.expander(f"**{display_name}** — {finding_count} findings", expanded=expanded):
        # Header row
        cols = st.columns([3, 1])
        with cols[0]:
            st.markdown(header, unsafe_allow_html=True)
        with cols[1]:
            st.markdown(f"Confidence: **{confidence:.0%}**")

        # Summary
        if agent_findings.summary:
            st.caption(agent_findings.summary)

        # Findings list
        if agent_findings.findings:
            for f in agent_findings.findings:
                sev_color = SEVERITY_COLORS.get(f.severity.value, "#6B7280")
                location = f"`{f.file}:{f.line}`" if f.file else ""

                st.markdown(
                    f'<div class="finding-card" style="border-left-color: {sev_color};">'
                    f'{_severity_badge(f.severity.value)} {location}<br/>'
                    f'{f.message}'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                if f.suggestion:
                    st.caption(f"Suggestion: {f.suggestion}")
