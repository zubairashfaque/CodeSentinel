"""Run ruff linter on changed files."""

from __future__ import annotations

import json
import subprocess

from loguru import logger

from src.graph.state import Finding, Severity

SEVERITY_MAP = {
    "E": Severity.MEDIUM,
    "W": Severity.LOW,
    "F": Severity.HIGH,
    "I": Severity.LOW,
    "UP": Severity.LOW,
    "B": Severity.HIGH,
    "C4": Severity.MEDIUM,
    "S": Severity.HIGH,
    "SIM": Severity.LOW,
    "D": Severity.LOW,
}


def _map_severity(code: str) -> Severity:
    """Map a ruff rule code to severity."""
    for prefix, sev in SEVERITY_MAP.items():
        if code.startswith(prefix):
            return sev
    return Severity.INFO


def run_ruff(
    repo_path: str,
    rules: list[str] | None = None,
    changed_files: list[str] | None = None,
    timeout: int = 60,
) -> list[Finding]:
    """Run ruff and return findings."""
    cmd = ["ruff", "check", "--output-format", "json"]
    if rules:
        cmd.extend(["--select", ",".join(rules)])
    if changed_files:
        cmd.extend(changed_files)
    else:
        cmd.append(".")

    logger.debug("Running ruff: {}", " ".join(cmd))
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=repo_path,
    )

    findings: list[Finding] = []
    if result.stdout.strip():
        try:
            violations = json.loads(result.stdout)
            for v in violations:
                findings.append(
                    Finding(
                        agent="ruff",
                        severity=_map_severity(v.get("code", "")),
                        category=v.get("code", ""),
                        file=v.get("filename", ""),
                        line=v.get("location", {}).get("row", 0),
                        message=v.get("message", ""),
                        suggestion=v.get("fix", {}).get("message", "") if v.get("fix") else "",
                    )
                )
        except json.JSONDecodeError:
            logger.warning("Failed to parse ruff JSON output")

    return findings
