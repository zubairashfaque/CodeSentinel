"""Evaluate review quality using the review_quality dataset."""

from __future__ import annotations

import json
from pathlib import Path

from evals.scorers.review_scorers import findings_count_accuracy, verdict_accuracy


def run_eval():
    """Run review quality evaluation."""
    dataset_path = Path(__file__).parent / "datasets" / "review_quality.json"
    dataset = json.loads(dataset_path.read_text())

    print(f"Running review quality eval on {len(dataset)} samples...")
    # Placeholder: would invoke the graph for each sample
    print("Eval framework ready. Connect to graph.invoke() for full evaluation.")


if __name__ == "__main__":
    run_eval()
