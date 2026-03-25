"""Style & Formatting agent: checks code style using ruff and black."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import AgentFindings, ReviewState
from src.tools.black_runner import check_black
from src.tools.ruff_runner import run_ruff

STYLE_RULES = ["E", "W", "F", "I", "UP", "E711", "E712"]

STYLE_SYSTEM_PROMPT = (
    """You are a code style reviewer. Given the tool findings """
    """from ruff and black, summarize the style issues found. """
    """Group by category and provide actionable feedback. """
    """Be concise."""
)


def create_style_formatting_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a style & formatting review node."""

    def style_formatting_node(
        state: ReviewState, config: RunnableConfig | None = None
    ) -> dict[str, Any]:
        """Run style and formatting checks."""
        repo_path = state.repo_path
        changed_files = state.metadata.files_changed

        # Run tools
        ruff_findings = run_ruff(repo_path, rules=STYLE_RULES, changed_files=changed_files)
        black_findings = check_black(repo_path, changed_files=changed_files)

        all_findings = ruff_findings + black_findings

        # LLM summary
        summary = ""
        if all_findings:
            findings_text = "\n".join(
                f"- [{f.severity.value}] {f.file}:{f.line} {f.message}" for f in all_findings[:20]
            )
            messages = [
                SystemMessage(content=STYLE_SYSTEM_PROMPT),
                HumanMessage(content=f"Findings:\n{findings_text}"),
            ]
            try:
                response = llm.invoke(messages, config=config)
                summary = response.content or ""
            except Exception as e:
                logger.warning("Style LLM summary failed: {}", e)
                summary = f"Found {len(all_findings)} style issues"

        agent_result = AgentFindings(
            agent_name="style_formatting",
            findings=all_findings,
            summary=summary,
            confidence=0.9,
        )

        logger.info("Style & Formatting: {} findings", len(all_findings))
        return {"agent_findings": {**state.agent_findings, "style_formatting": agent_result}}

    return style_formatting_node
