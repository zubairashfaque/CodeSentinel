"""CSS constants and style injection for the Streamlit UI."""

from __future__ import annotations

import streamlit as st

# Severity colors
SEVERITY_COLORS = {
    "critical": "#EF4444",
    "high": "#F97316",
    "medium": "#F59E0B",
    "low": "#3B82F6",
    "info": "#6B7280",
}

# DAG node status colors
STATUS_COLORS = {
    "inactive": "#4A4A4A",
    "running": "#3B82F6",
    "done_clean": "#22C55E",
    "done_findings": "#F59E0B",
    "error": "#EF4444",
}

# Verdict colors
VERDICT_COLORS = {
    "approve": "#22C55E",
    "request_changes": "#F59E0B",
    "escalate": "#EF4444",
}

CUSTOM_CSS = """
<style>
/* Severity badges */
.severity-badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 0.75rem;
    font-weight: 600;
    color: white;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
.severity-critical { background-color: #EF4444; }
.severity-high { background-color: #F97316; }
.severity-medium { background-color: #F59E0B; color: #1a1a1a; }
.severity-low { background-color: #3B82F6; }
.severity-info { background-color: #6B7280; }

/* Agent status indicators */
.status-dot {
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    margin-right: 6px;
}
.status-inactive { background-color: #4A4A4A; }
.status-running { background-color: #3B82F6; animation: pulse 1.5s infinite; }
.status-done_clean { background-color: #22C55E; }
.status-done_findings { background-color: #F59E0B; }
.status-error { background-color: #EF4444; }

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
}

/* Verdict banner */
.verdict-banner {
    padding: 16px 24px;
    border-radius: 12px;
    text-align: center;
    font-size: 1.5rem;
    font-weight: 700;
    color: white;
    margin-bottom: 16px;
}

/* Finding card */
.finding-card {
    border-left: 4px solid;
    padding: 12px 16px;
    margin-bottom: 8px;
    background: rgba(255,255,255,0.03);
    border-radius: 0 8px 8px 0;
}

/* All-clear badge */
.all-clear {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 12px;
    background-color: #22C55E;
    color: white;
    font-weight: 600;
    font-size: 0.8rem;
}

/* DAG legend */
.dag-legend {
    display: flex;
    gap: 16px;
    flex-wrap: wrap;
    padding: 8px 0;
    font-size: 0.8rem;
}
.dag-legend-item {
    display: flex;
    align-items: center;
    gap: 4px;
}
</style>
"""


def inject_custom_css():
    """Inject custom CSS into the Streamlit page."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
