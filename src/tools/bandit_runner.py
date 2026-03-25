"""Run bandit security scanner."""

from __future__ import annotations

import json
import subprocess

from loguru import logger

from src.graph.state import Finding, Severity

_BANDIT_SEVERITY_MAP = {
    "HIGH": Severity.HIGH,
    "MEDIUM": Severity.MEDIUM,
    "LOW": Severity.LOW,
}


def run_bandit(
    repo_path: str,
    changed_files: list[str] | None = None,
    timeout: int = 60,
) -> list[Finding]:
    """Run bandit and return security findings."""
    cmd = ["bandit", "-f", "json", "-r"]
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
        for issue in data.get("results", []):
            findings.append(
                Finding(
                    agent="bandit",
                    severity=_BANDIT_SEVERITY_MAP.get(
                        issue.get("issue_severity", "LOW"), Severity.LOW
                    ),
                    category=issue.get("test_id", ""),
                    file=issue.get("filename", ""),
                    line=issue.get("line_number", 0),
                    message=issue.get("issue_text", ""),
                    suggestion=f"CWE: {issue.get('issue_cwe', {}).get('id', 'N/A')}",
                )
            )
    except json.JSONDecodeError:
        logger.warning("Failed to parse bandit JSON output")

    return findings
