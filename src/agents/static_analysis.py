"""Static Analysis agent: deeper code analysis with ruff and pylint."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import AgentFindings, ReviewState
from src.tools.pylint_runner import run_pylint
from src.tools.ruff_runner import run_ruff

STATIC_RULES = ["B", "C4", "S", "SIM"]
PYLINT_CHECKS = ["W0603", "W0612", "W0611", "R0911", "R0912"]

STATIC_SYSTEM_PROMPT = (
    """You are a static analysis expert. Given the tool """
    """findings from ruff and pylint, provide a summary of """
    """code quality issues. Focus on bugs, complexity, and """
    """maintainability concerns. Be concise."""
)


def create_static_analysis_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a static analysis review node."""

    def static_analysis_node(
        state: ReviewState, config: RunnableConfig | None = None
    ) -> dict[str, Any]:
        """Run static analysis checks."""
        repo_path = state.repo_path
        changed_files = state.metadata.files_changed

        ruff_findings = run_ruff(repo_path, rules=STATIC_RULES, changed_files=changed_files)
        pylint_findings = run_pylint(repo_path, changed_files=changed_files, enable=PYLINT_CHECKS)

        all_findings = ruff_findings + pylint_findings

        # LLM summary
        summary = ""
        if all_findings:
            findings_text = "\n".join(
                f"- [{f.severity.value}] {f.file}:{f.line} {f.message}" for f in all_findings[:20]
            )
            messages = [
                SystemMessage(content=STATIC_SYSTEM_PROMPT),
                HumanMessage(content=f"Findings:\n{findings_text}"),
            ]
            try:
                response = llm.invoke(messages, config=config)
                summary = response.content or ""
            except Exception as e:
                logger.warning("Static analysis LLM summary failed: {}", e)
                summary = f"Found {len(all_findings)} static analysis issues"

        agent_result = AgentFindings(
            agent_name="static_analysis",
            findings=all_findings,
            summary=summary,
            confidence=0.9,
        )

        logger.info("Static Analysis: {} findings", len(all_findings))
        return {"agent_findings": {**state.agent_findings, "static_analysis": agent_result}}

    return static_analysis_node
