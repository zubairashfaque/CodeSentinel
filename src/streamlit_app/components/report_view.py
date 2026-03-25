"""Enhanced final report display with Cause → Effect → Solution format."""

from __future__ import annotations

import streamlit as st

from src.graph.state import FinalReport, Verdict
from src.streamlit_app.components.finding_enrichment import enrich_finding
from src.streamlit_app.components.styles import SEVERITY_COLORS, VERDICT_COLORS


def _verdict_label(verdict: Verdict) -> str:
    """Human-readable verdict label."""
    return verdict.value.replace("_", " ").upper()


def render_final_report(report: FinalReport, agent_results: dict | None = None):
    """Render the full detailed report after all agents complete.

    Args:
        report: The FinalReport from the synthesis agent.
        agent_results: Optional dict of agent_key -> AgentFindings for summaries.
    """
    if not report:
        st.warning("No report generated.")
        return

    # --- Verdict Banner ---
    color = VERDICT_COLORS.get(report.verdict.value, "#6B7280")
    label = _verdict_label(report.verdict)
    st.markdown(
        f'<div class="verdict-banner" style="background-color: {color};">'
        f'{label}</div>',
        unsafe_allow_html=True,
    )

    # --- Metrics Row ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Findings", report.total_findings)
    col2.metric("Agents Run", len(report.agent_summaries))
    critical_count = len(report.findings_by_severity.get("critical", []))
    col3.metric("Critical", critical_count)
    high_count = len(report.findings_by_severity.get("high", []))
    col4.metric("High", high_count)

    # --- Summary ---
    st.subheader("Summary")
    st.markdown(report.summary)

    # --- Detailed Findings by Severity ---
    if report.findings_by_severity:
        st.subheader("Detailed Findings")
        st.caption("Each finding includes Root Cause Analysis, Impact Assessment, and Recommended Solution.")

        for sev in ["critical", "high", "medium", "low", "info"]:
            findings = report.findings_by_severity.get(sev, [])
            if not findings:
                continue

            sev_color = SEVERITY_COLORS.get(sev, "#6B7280")
            expanded = sev in ("critical", "high")

            with st.expander(
                f"{sev.upper()} — {len(findings)} finding{'s' if len(findings) != 1 else ''}",
                expanded=expanded,
            ):
                for f in findings:
                    enriched = enrich_finding(f)
                    location = f"`{f.file}:{f.line}`" if f.file else ""
                    agent_label = f.agent.replace("_", " ").title()

                    # Finding header
                    st.markdown(
                        f'<div class="finding-card" style="border-left-color: {sev_color};">'
                        f'<span class="severity-badge severity-{sev}">{sev.upper()}</span> '
                        f'<strong>{agent_label}</strong> {location}'
                        f'<br/><em>{f.message}</em></div>',
                        unsafe_allow_html=True,
                    )

                    # Root Cause
                    st.markdown("**Root Cause** *(Why this happens)*")
                    st.info(enriched.root_cause)

                    # Impact
                    st.markdown("**Impact** *(What happens if not fixed)*")
                    st.warning(enriched.impact)

                    # Solution
                    st.markdown("**Solution**")
                    st.success(enriched.solution)

                    # Best Practice Reference
                    st.markdown(
                        f"**Best Practice Reference:** "
                        f"[{enriched.best_practice_name}]({enriched.best_practice_url})"
                    )
                    points_md = "\n".join(f"- {p}" for p in enriched.best_practice_points[:3])
                    st.caption(points_md)

                    st.divider()

    # --- Conventional Comments ---
    if report.conventional_comments:
        st.subheader("Conventional Comments")
        for cc in report.conventional_comments:
            sev_color = SEVERITY_COLORS.get(cc.severity.value, "#6B7280")
            location = f"`{cc.file}:{cc.line}`" if cc.file else ""
            st.markdown(
                f'<div class="finding-card" style="border-left-color: {sev_color};">'
                f'<strong>{cc.label}</strong> '
                f'<span class="severity-badge severity-{cc.severity.value}">'
                f'{cc.severity.value}</span> '
                f'{location}<br/>{cc.body}</div>',
                unsafe_allow_html=True,
            )

    # --- Per-Agent Summaries ---
    if report.agent_summaries:
        st.subheader("Agent Summaries")
        for agent, summary in report.agent_summaries.items():
            display_name = agent.replace("_", " ").title()
            with st.expander(display_name):
                st.markdown(summary)

                # Show agent-specific findings count if available
                if agent_results and agent in agent_results:
                    af = agent_results[agent]
                    count = len(af.findings)
                    if count > 0:
                        st.caption(f"{count} finding{'s' if count != 1 else ''} reported")
                    else:
                        st.markdown('<span class="all-clear">All Clear</span>', unsafe_allow_html=True)
