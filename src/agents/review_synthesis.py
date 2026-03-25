"""Review Synthesis agent: produces final report with Conventional Comments."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import (
    ConventionalComment,
    FinalReport,
    Finding,
    ReviewState,
    Severity,
    Verdict,
)

SYNTHESIS_SYSTEM_PROMPT = (
    """You are a senior code reviewer synthesizing findings """
    """from multiple specialized review agents into a final """
    """review.

Your output must include:
1. A verdict: approve, request_changes, or escalate
2. A summary of the review
3. Conventional Comments format for each significant finding:
   - Label: suggestion, issue, nitpick, praise, thought, todo
   - Format: `<label> (<severity>): <body>`

Rules:
- Critical or High severity findings → request_changes
- If escalations exist → escalate
- Group findings by severity
- Limit to top 20 most important findings
- Be constructive and specific"""
)


def create_review_synthesis_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a review synthesis node."""

    def review_synthesis_node(
        state: ReviewState, config: RunnableConfig | None = None
    ) -> dict[str, Any]:
        """Synthesize all findings into a final report."""
        # Collect all findings
        all_findings: list[Finding] = []
        agent_summaries: dict[str, str] = {}
        for name, af in state.agent_findings.items():
            all_findings.extend(af.findings)
            agent_summaries[name] = af.summary

        # Group by severity
        findings_by_severity: dict[str, list[Finding]] = {}
        for f in all_findings:
            sev = f.severity.value
            if sev not in findings_by_severity:
                findings_by_severity[sev] = []
            findings_by_severity[sev].append(f)

        # Determine verdict
        has_critical = len(findings_by_severity.get("critical", [])) > 0
        has_high = len(findings_by_severity.get("high", [])) > 0
        has_escalations = len(state.escalations) > 0

        if has_escalations:
            verdict = Verdict.ESCALATE
        elif has_critical or has_high:
            verdict = Verdict.REQUEST_CHANGES
        else:
            verdict = Verdict.APPROVE

        # Build findings summary for LLM
        findings_text = ""
        for sev in ["critical", "high", "medium", "low", "info"]:
            items = findings_by_severity.get(sev, [])
            if items:
                findings_text += f"\n## {sev.upper()} ({len(items)})\n"
                for f in items[:5]:
                    findings_text += f"- [{f.agent}] {f.file}:{f.line} {f.message}\n"

        agent_summary_text = "\n".join(
            f"- {name}: {summary}" for name, summary in agent_summaries.items()
        )

        messages = [
            SystemMessage(content=SYNTHESIS_SYSTEM_PROMPT),
            HumanMessage(
                content=f"Verdict: {verdict.value}\n\n"
                f"Agent summaries:\n{agent_summary_text}\n\n"
                f"Findings by severity:\n{findings_text}\n\n"
                f"Test assessment: quality_score={state.test_assessment.quality_score:.2f}\n"
                f"Escalations: {len(state.escalations)}"
            ),
        ]

        try:
            response = llm.invoke(messages, config=config)
            summary = response.content or ""
        except Exception as e:
            logger.warning("Synthesis LLM failed: {}", e)
            summary = f"Review complete: {len(all_findings)} findings, verdict: {verdict.value}"

        # Build conventional comments from top findings
        comments: list[ConventionalComment] = []
        for f in sorted(all_findings, key=lambda x: list(Severity).index(x.severity))[:20]:
            label = "issue" if f.severity in (Severity.CRITICAL, Severity.HIGH) else "suggestion"
            if f.severity == Severity.INFO:
                label = "nitpick"
            comments.append(
                ConventionalComment(
                    label=label,
                    severity=f.severity,
                    file=f.file,
                    line=f.line,
                    body=f"{f.message}. {f.suggestion}" if f.suggestion else f.message,
                )
            )

        final_report = FinalReport(
            verdict=verdict,
            summary=summary,
            findings_by_severity=findings_by_severity,
            conventional_comments=comments,
            total_findings=len(all_findings),
            agent_summaries=agent_summaries,
        )

        logger.info(
            "Synthesis: verdict={}, {} findings, {} comments",
            verdict.value,
            len(all_findings),
            len(comments),
        )
        return {"final_report": final_report}

    return review_synthesis_node
