"""Docs & Type Annotations agent: checks docstrings and type hints."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import AgentFindings, ReviewState
from src.tools.ast_visitors import check_docstrings
from src.tools.mypy_runner import run_mypy
from src.tools.ruff_runner import run_ruff

DOCS_SYSTEM_PROMPT = (
    """You are a documentation and type safety reviewer. """
    """Given the tool findings, summarize documentation gaps """
    """and type annotation issues. Prioritize public API """
    """surfaces. Be concise."""
)


def create_docs_types_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a docs & types review node."""

    def docs_types_node(state: ReviewState, config: RunnableConfig | None = None) -> dict[str, Any]:
        """Check docstrings and type annotations."""
        repo_path = state.repo_path
        changed_files = state.metadata.files_changed

        # Ruff D rules for docstrings
        ruff_findings = run_ruff(repo_path, rules=["D"], changed_files=changed_files)

        # Mypy for type checking
        mypy_findings = run_mypy(repo_path, changed_files=changed_files)

        # AST docstring checks
        ast_findings = []
        for f in changed_files:
            full_path = str(Path(repo_path) / f)
            ast_findings.extend(check_docstrings(full_path))

        all_findings = ruff_findings + mypy_findings + ast_findings

        # LLM summary
        summary = ""
        if all_findings:
            findings_text = "\n".join(
                f"- [{f.severity.value}] {f.file}:{f.line} {f.message}" for f in all_findings[:20]
            )
            messages = [
                SystemMessage(content=DOCS_SYSTEM_PROMPT),
                HumanMessage(content=f"Findings:\n{findings_text}"),
            ]
            try:
                response = llm.invoke(messages, config=config)
                summary = response.content or ""
            except Exception as e:
                logger.warning("Docs LLM summary failed: {}", e)
                summary = f"Found {len(all_findings)} docs/type issues"

        agent_result = AgentFindings(
            agent_name="docs_types",
            findings=all_findings,
            summary=summary,
            confidence=0.85,
        )

        logger.info("Docs & Types: {} findings", len(all_findings))
        return {"agent_findings": {**state.agent_findings, "docs_types": agent_result}}

    return docs_types_node
