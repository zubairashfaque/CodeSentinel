"""Performance agent: detects performance anti-patterns via AST analysis."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import AgentFindings, ReviewState
from src.tools.ast_visitors import check_perf_patterns, check_race_conditions

PERF_SYSTEM_PROMPT = (
    """You are a performance reviewer. Given the AST analysis """
    """findings about performance anti-patterns and race """
    """conditions, provide actionable optimization suggestions. """
    """Consider algorithmic complexity, memory usage, and """
    """concurrency safety. Be concise."""
)


def create_performance_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a performance review node."""

    def performance_node(
        state: ReviewState, config: RunnableConfig | None = None
    ) -> dict[str, Any]:
        """Check for performance issues."""
        repo_path = state.repo_path
        changed_files = state.metadata.files_changed

        all_findings = []
        for f in changed_files:
            full_path = str(Path(repo_path) / f)
            all_findings.extend(check_perf_patterns(full_path))
            all_findings.extend(check_race_conditions(full_path))

        # LLM analysis of code for deeper performance review
        summary = ""
        code_snippets = ""
        for f in changed_files[:3]:
            content = state.diff.file_contents.get(f, "")
            if content:
                code_snippets += f"\n--- {f} ---\n{content[:2000]}\n"

        if code_snippets:
            messages = [
                SystemMessage(content=PERF_SYSTEM_PROMPT),
                HumanMessage(
                    content=(
                        f"Tool findings:\n{len(all_findings)} "
                        f"issues found\n\nCode to review:\n"
                        f"{code_snippets}"
                    )
                ),
            ]
            try:
                response = llm.invoke(messages, config=config)
                summary = response.content or ""
            except Exception as e:
                logger.warning("Performance LLM review failed: {}", e)
                summary = f"Found {len(all_findings)} performance issues"

        agent_result = AgentFindings(
            agent_name="performance",
            findings=all_findings,
            summary=summary,
            confidence=0.75,
        )

        logger.info("Performance: {} findings", len(all_findings))
        return {"agent_findings": {**state.agent_findings, "performance": agent_result}}

    return performance_node
