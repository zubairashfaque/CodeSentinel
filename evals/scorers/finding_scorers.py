"""Scorers for individual finding accuracy evaluation."""

from __future__ import annotations

from typing import Any


def finding_category_match(
    output_findings: list[dict[str, Any]],
    expected_findings: list[dict[str, Any]],
) -> float:
    """Score whether expected finding categories were detected."""
    if not expected_findings:
        return 1.0 if not output_findings else 0.5

    expected_cats = {f["category"] for f in expected_findings}
    found_cats = {f.get("category", "") for f in output_findings}

    matches = expected_cats & found_cats
    return len(matches) / len(expected_cats) if expected_cats else 1.0


def severity_accuracy(
    output_findings: list[dict[str, Any]],
    expected_findings: list[dict[str, Any]],
) -> float:
    """Score whether severity levels match expected."""
    if not expected_findings:
        return 1.0

    score = 0.0
    for expected in expected_findings:
        for output in output_findings:
            if (
                output.get("category") == expected.get("category")
                and output.get("severity") == expected.get("severity")
            ):
                score += 1.0
                break

    return score / len(expected_findings)
