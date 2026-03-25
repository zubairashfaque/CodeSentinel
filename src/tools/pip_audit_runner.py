"""Run pip-audit for dependency vulnerability scanning."""

from __future__ import annotations

import json
import subprocess

from loguru import logger

from src.graph.state import Finding, Severity


def run_pip_audit(
    repo_path: str,
    timeout: int = 120,
) -> list[Finding]:
    """Run pip-audit and return vulnerability findings."""
    cmd = ["pip-audit", "--format", "json", "--strict"]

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
        for vuln in data.get("dependencies", []):
            for v in vuln.get("vulns", []):
                findings.append(
                    Finding(
                        agent="pip-audit",
                        severity=Severity.HIGH,
                        category="dependency-vulnerability",
                        message=(
                            f"{vuln.get('name')}=="
                            f"{vuln.get('version')}: "
                            f"{v.get('id', '')} - "
                            f"{v.get('description', '')}"
                        ),
                        suggestion=f"Upgrade to {v.get('fix_versions', ['N/A'])}",
                    )
                )
    except json.JSONDecodeError:
        logger.warning("Failed to parse pip-audit JSON output")

    return findings
