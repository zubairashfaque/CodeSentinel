"""PR Intake agent: extracts PR metadata, diff, and project config."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import DiffContext, PRMetadata, ProjectConfig, ReviewState
from src.tools.git_ops import (
    clone_repo,
    detect_project_config,
    extract_diff,
    get_changed_files,
    get_file_contents,
    get_loc_stats,
)

PR_INTAKE_SYSTEM_PROMPT = (
    """You are a PR intake analyst. Given the PR diff and """
    """metadata, provide a concise summary of what this PR """
    """does. Focus on:
1. The purpose/intent of the changes
2. Key files modified and why
3. Any potential risk areas

Be concise and factual."""
)


def create_pr_intake_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a PR intake node function."""

    def pr_intake_node(state: ReviewState, config: RunnableConfig | None = None) -> dict[str, Any]:
        """Extract PR metadata, diff context, and project configuration."""
        repo_path = state.repo_path

        # If we have a PR URL but no local repo, clone it
        if state.pr_url and not repo_path:
            repo_path = clone_repo(state.pr_url, target_dir=settings.temp_clone_dir)

        # Extract diff and changed files
        try:
            raw_diff = extract_diff(repo_path)
            changed_files = get_changed_files(repo_path)
        except RuntimeError:
            raw_diff = ""
            changed_files = []

        # Filter to Python files only
        py_files = [f for f in changed_files if f.endswith(".py")]

        # Get file contents
        file_contents = get_file_contents(repo_path, py_files)

        # Calculate LOC
        loc_added, loc_removed = get_loc_stats(raw_diff)

        # Detect project config
        proj_config = detect_project_config(repo_path)

        metadata = PRMetadata(
            url=state.pr_url,
            title=state.metadata.title or "Local Review",
            loc_added=loc_added,
            loc_removed=loc_removed,
            files_changed=py_files,
        )

        diff = DiffContext(
            raw_diff=raw_diff,
            changed_files=[{"path": f, "language": "python"} for f in py_files],
            file_contents=file_contents,
        )

        project_config = ProjectConfig(
            has_pyproject=proj_config.get("has_pyproject", False),
            has_precommit=proj_config.get("has_precommit", False),
            linter_config=proj_config,
        )

        # LLM summary of the PR
        if py_files and raw_diff:
            diff_preview = raw_diff[:3000]
            messages = [
                SystemMessage(content=PR_INTAKE_SYSTEM_PROMPT),
                HumanMessage(content=f"Files changed: {py_files}\n\nDiff preview:\n{diff_preview}"),
            ]
            try:
                response = llm.invoke(messages, config=config)
                metadata.title = response.content[:200] if response.content else metadata.title
            except Exception as e:
                logger.warning("LLM summary failed: {}", e)

        logger.info(
            "PR Intake: {} files, +{} -{} LOC",
            len(py_files),
            loc_added,
            loc_removed,
        )

        return {
            "metadata": metadata,
            "diff": diff,
            "project_config": project_config,
            "repo_path": repo_path,
        }

    return pr_intake_node
