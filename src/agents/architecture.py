"""Architecture & Design agent: reviews code structure and design patterns."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import AgentFindings, ReviewState
from src.tools.ast_visitors import (
    check_circular_imports,
    check_function_length,
    check_global_mutable_state,
)

ARCH_SYSTEM_PROMPT = (
    """You are a software architecture reviewer. Given the code """
    """structure analysis (function lengths, global state, imports) """
    """and the PR diff, assess:
1. Code organization and modularity
2. Separation of concerns
3. Design pattern adherence
4. Coupling and cohesion

Provide specific, actionable recommendations. Be concise."""
)


def create_architecture_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create an architecture review node."""

    def architecture_node(
        state: ReviewState, config: RunnableConfig | None = None
    ) -> dict[str, Any]:
        """Review code architecture and design."""
        repo_path = state.repo_path
        changed_files = state.metadata.files_changed

        all_findings = []
        for f in changed_files:
            full_path = str(Path(repo_path) / f)
            all_findings.extend(check_function_length(full_path))
            all_findings.extend(check_global_mutable_state(full_path))
            all_findings.extend(check_circular_imports(full_path))

        # LLM architecture review
        summary = ""
        code_overview = "\n".join(f"- {f}" for f in changed_files)
        messages = [
            SystemMessage(content=ARCH_SYSTEM_PROMPT),
            HumanMessage(
                content=f"Changed files:\n{code_overview}\n\n"
                f"Tool findings: {len(all_findings)} issues\n\n"
                f"Diff preview:\n{state.diff.raw_diff[:3000]}"
            ),
        ]
        try:
            response = llm.invoke(messages, config=config)
            summary = response.content or ""
        except Exception as e:
            logger.warning("Architecture LLM review failed: {}", e)
            summary = f"Found {len(all_findings)} architecture issues"

        agent_result = AgentFindings(
            agent_name="architecture",
            findings=all_findings,
            summary=summary,
            confidence=0.7,
        )

        logger.info("Architecture: {} findings", len(all_findings))
        return {"agent_findings": {**state.agent_findings, "architecture": agent_result}}

    return architecture_node
