"""Run pylint with specific checks enabled."""

from __future__ import annotations

import json
import subprocess

from loguru import logger

from src.graph.state import Finding, Severity

_PYLINT_TYPE_MAP = {
    "convention": Severity.LOW,
    "refactor": Severity.LOW,
    "warning": Severity.MEDIUM,
    "error": Severity.HIGH,
    "fatal": Severity.CRITICAL,
}


def run_pylint(
    repo_path: str,
    changed_files: list[str] | None = None,
    enable: list[str] | None = None,
    timeout: int = 60,
) -> list[Finding]:
    """Run pylint and return findings."""
    cmd = ["pylint", "--output-format", "json2"]
    if enable:
        cmd.extend(["--disable", "all", "--enable", ",".join(enable)])
    if changed_files:
        cmd.extend(changed_files)
    else:
        cmd.append(".")

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=repo_path,
    )

    findings: list[Finding] = []
    try:
        data = json.loads(result.stdout) if result.stdout.strip() else {}
        for msg in data.get("messages", []):
            findings.append(
                Finding(
                    agent="pylint",
                    severity=_PYLINT_TYPE_MAP.get(msg.get("type", ""), Severity.INFO),
                    category=msg.get("symbol", ""),
                    file=msg.get("path", ""),
                    line=msg.get("line", 0),
                    message=msg.get("message", ""),
                )
            )
    except json.JSONDecodeError:
        logger.warning("Failed to parse pylint JSON output")

    return findings
