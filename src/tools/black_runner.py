"""Run black formatter check on changed files."""

from __future__ import annotations

import subprocess

from src.graph.state import Finding, Severity


def check_black(
    repo_path: str,
    changed_files: list[str] | None = None,
    timeout: int = 60,
) -> list[Finding]:
    """Run black --check and return formatting findings."""
    cmd = ["black", "--check", "--diff"]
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
    if result.returncode != 0:
        for line in result.stdout.split("\n"):
            if line.startswith("would reformat"):
                file_path = line.replace("would reformat ", "").strip()
                findings.append(
                    Finding(
                        agent="black",
                        severity=Severity.LOW,
                        category="formatting",
                        file=file_path,
                        message="File would be reformatted by black",
                        suggestion="Run `black` to auto-format",
                    )
                )
        if not findings and result.stderr:
            findings.append(
                Finding(
                    agent="black",
                    severity=Severity.LOW,
                    category="formatting",
                    message=f"black check failed: {result.stderr[:200]}",
                )
            )

    return findings
