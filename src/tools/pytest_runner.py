"""Run pytest and return structured results."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from src.graph.state import ExecutorResults


def run_pytest(
    test_path: str,
    repo_path: str | None = None,
    randomly: bool = True,
    coverage: bool = True,
    timeout: int = 120,
) -> ExecutorResults:
    """Run pytest and return structured results."""
    cmd = ["python", "-m", "pytest", test_path, "-v", "--tb=short"]
    if randomly:
        cmd.append("-p randomly")
    if coverage:
        cmd.extend(["--cov", "--cov-report", "json:cov_report.json"])

    cwd = repo_path or str(Path(test_path).parent)

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=cwd,
    )

    output = result.stdout + result.stderr
    syntax_error = "SyntaxError" in output or "IndentationError" in output

    # Parse test counts from output
    passed = failed = errors = skipped = 0
    for line in output.split("\n"):
        if "passed" in line or "failed" in line or "error" in line:
            import re

            counts = re.findall(r"(\d+) (passed|failed|error|skipped)", line)
            for count, label in counts:
                if label == "passed":
                    passed = int(count)
                elif label == "failed":
                    failed = int(count)
                elif label == "error":
                    errors = int(count)
                elif label == "skipped":
                    skipped = int(count)

    # Try to read coverage
    coverage_pct = 0.0
    cov_file = Path(cwd) / "cov_report.json"
    if cov_file.exists():
        try:
            cov_data = json.loads(cov_file.read_text())
            coverage_pct = cov_data.get("totals", {}).get("percent_covered", 0.0)
        except (json.JSONDecodeError, KeyError):
            pass

    return ExecutorResults(
        passed=passed,
        failed=failed,
        errors=errors,
        skipped=skipped,
        total=passed + failed + errors + skipped,
        coverage_pct=coverage_pct,
        output=output[:5000],
        test_file=test_path,
        syntax_error=syntax_error,
    )
