"""Run mypy type checker."""

from __future__ import annotations

import subprocess

from src.graph.state import Finding, Severity


def run_mypy(
    repo_path: str,
    changed_files: list[str] | None = None,
    strict: bool = True,
    timeout: int = 120,
) -> list[Finding]:
    """Run mypy and return type-checking findings."""
    cmd = ["mypy"]
    if strict:
        cmd.append("--strict")
    cmd.extend(["--no-error-summary", "--show-column-numbers"])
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
    for line in result.stdout.strip().split("\n"):
        if not line or ":" not in line:
            continue
        parts = line.split(":", maxsplit=3)
        if len(parts) >= 4:
            file_path = parts[0].strip()
            try:
                line_num = int(parts[1].strip())
            except ValueError:
                line_num = 0
            severity = Severity.MEDIUM if "error" in parts[2].lower() else Severity.LOW
            message = parts[3].strip() if len(parts) > 3 else line
            findings.append(
                Finding(
                    agent="mypy",
                    severity=severity,
                    category="type-error",
                    file=file_path,
                    line=line_num,
                    message=message,
                )
            )

    return findings
