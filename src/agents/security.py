"""Security agent: scans for vulnerabilities using bandit and pip-audit."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import AgentFindings, ReviewState
from src.tools.bandit_runner import run_bandit
from src.tools.pip_audit_runner import run_pip_audit

SECURITY_SYSTEM_PROMPT = (
    """You are a security reviewer. Given the findings from """
    """bandit (SAST) and pip-audit (dependency vulnerabilities), """
    """provide a security assessment. Classify each finding by """
    """risk level and recommend mitigations. Be concise."""
)


def create_security_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a security review node."""

    def security_node(state: ReviewState, config: RunnableConfig | None = None) -> dict[str, Any]:
        """Run security scans."""
        repo_path = state.repo_path
        changed_files = state.metadata.files_changed

        bandit_findings = run_bandit(repo_path, changed_files=changed_files)
        pip_findings = run_pip_audit(repo_path)

        all_findings = bandit_findings + pip_findings

        # LLM summary
        summary = ""
        if all_findings:
            findings_text = "\n".join(
                f"- [{f.severity.value}] {f.file}:{f.line} {f.message}" for f in all_findings[:20]
            )
            messages = [
                SystemMessage(content=SECURITY_SYSTEM_PROMPT),
                HumanMessage(content=f"Security findings:\n{findings_text}"),
            ]
            try:
                response = llm.invoke(messages, config=config)
                summary = response.content or ""
            except Exception as e:
                logger.warning("Security LLM summary failed: {}", e)
                summary = f"Found {len(all_findings)} security issues"

        agent_result = AgentFindings(
            agent_name="security",
            findings=all_findings,
            summary=summary,
            confidence=0.85,
        )

        logger.info("Security: {} findings", len(all_findings))
        return {"agent_findings": {**state.agent_findings, "security": agent_result}}

    return security_node
