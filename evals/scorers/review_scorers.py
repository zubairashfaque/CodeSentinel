"""Scorers for review quality evaluation."""

from __future__ import annotations

from typing import Any


def verdict_accuracy(output: dict[str, Any], expected: dict[str, Any]) -> float:
    """Score whether the verdict matches expected."""
    if output.get("verdict") == expected.get("verdict"):
        return 1.0
    return 0.0


def findings_count_accuracy(output: dict[str, Any], expected: dict[str, Any]) -> float:
    """Score whether findings count is within expected range."""
    count = output.get("total_findings", 0)
    min_f = expected.get("min_findings", 0)
    max_f = expected.get("max_findings", 100)
    if min_f <= count <= max_f:
        return 1.0
    return 0.0
