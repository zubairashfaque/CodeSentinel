"""Example: Review a GitHub PR by URL."""

from __future__ import annotations

import sys

from loguru import logger

from src.config.settings import get_settings
from src.graph.builder import build_graph
from src.graph.state import ReviewState
from src.observability import configure_observability, get_callbacks


def main(pr_url: str) -> None:
    """Run a review on a GitHub PR."""
    settings = get_settings()
    obs_manager = configure_observability(settings)

    logger.info("Building review graph...")
    graph = build_graph(settings, obs_manager)

    initial_state = ReviewState(pr_url=pr_url)

    logger.info("Starting review of: {}", pr_url)
    result = graph.invoke(
        initial_state,
        config={"callbacks": get_callbacks(obs_manager)},
    )

    report = result["final_report"]
    print(f"\n{'='*60}")
    print(f"REVIEW VERDICT: {report.verdict.value.upper()}")
    print(f"Total findings: {report.total_findings}")
    print(f"{'='*60}")
    print(f"\nSummary:\n{report.summary}")

    if report.conventional_comments:
        print(f"\n{'─'*60}")
        print("Conventional Comments:")
        for cc in report.conventional_comments:
            print(f"  {cc.label} ({cc.severity.value}): {cc.file}:{cc.line} — {cc.body}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python review_github_pr.py <pr_url>")
        sys.exit(1)
    main(sys.argv[1])
