"""Git operations: clone, diff extraction, file listing."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from loguru import logger


def clone_repo(url: str, target_dir: str | None = None, branch: str = "main") -> str:
    """Clone a repository and return the local path."""
    if target_dir is None:
        target_dir = tempfile.mkdtemp(prefix="pr_review_")
    else:
        # If target_dir exists from a previous run, clean it up
        target_path = Path(target_dir)
        if target_path.exists():
            shutil.rmtree(target_path)
    logger.info("Cloning {} into {}", url, target_dir)
    result = subprocess.run(
        ["git", "clone", "--depth", "50", "--branch", branch, url, target_dir],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Git clone failed: {result.stderr}")
    return target_dir


def extract_diff(repo_path: str, base_branch: str = "main", head_branch: str = "HEAD") -> str:
    """Extract diff between two branches."""
    result = subprocess.run(
        ["git", "diff", f"{base_branch}...{head_branch}"],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=repo_path,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Git diff failed: {result.stderr}")
    return result.stdout


def get_changed_files(
    repo_path: str,
    base_branch: str = "main",
    head_branch: str = "HEAD",
) -> list[str]:
    """Get list of changed files between branches."""
    result = subprocess.run(
        ["git", "diff", "--name-only", f"{base_branch}...{head_branch}"],
        capture_output=True,
        text=True,
        timeout=30,
        cwd=repo_path,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Git diff --name-only failed: {result.stderr}")
    return [f for f in result.stdout.strip().split("\n") if f]


def get_file_contents(repo_path: str, files: list[str]) -> dict[str, str]:
    """Read contents of specified files from the repo."""
    contents: dict[str, str] = {}
    for file_path in files:
        full_path = Path(repo_path) / file_path
        if full_path.exists() and full_path.is_file():
            try:
                contents[file_path] = full_path.read_text(encoding="utf-8", errors="replace")
            except Exception as e:
                logger.warning("Could not read {}: {}", file_path, e)
    return contents


def get_loc_stats(diff_text: str) -> tuple[int, int]:
    """Count lines added and removed from a unified diff."""
    added = 0
    removed = 0
    for line in diff_text.split("\n"):
        if line.startswith("+") and not line.startswith("+++"):
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            removed += 1
    return added, removed


def detect_project_config(repo_path: str) -> dict[str, Any]:
    """Detect project configuration files."""
    path = Path(repo_path)
    return {
        "has_pyproject": (path / "pyproject.toml").exists(),
        "has_precommit": (path / ".pre-commit-config.yaml").exists(),
        "has_ruff_config": (path / "ruff.toml").exists() or (path / ".ruff.toml").exists(),
        "has_mypy_config": (path / "mypy.ini").exists() or (path / ".mypy.ini").exists(),
    }
