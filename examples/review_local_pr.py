"""Example: Review a local git repository."""

from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

from src.config.settings import get_settings
from src.graph.builder import build_graph
from src.graph.state import ReviewState
from src.observability import configure_observability, get_callbacks


def main(repo_path: str) -> None:
    """Run a review on a local repository."""
    settings = get_settings()
    obs_manager = configure_observability(settings)

    logger.info("Building review graph...")
    graph = build_graph(settings, obs_manager)

    initial_state = ReviewState(repo_path=repo_path)

    logger.info("Starting review of: {}", repo_path)
    result = graph.invoke(
        initial_state,
        config={"callbacks": get_callbacks(obs_manager)},
    )

    # Print results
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

    print(f"\nAgent summaries:")
    for agent, summary in report.agent_summaries.items():
        print(f"  {agent}: {summary[:100]}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python review_local_pr.py <repo_path>")
        sys.exit(1)
    main(sys.argv[1])
