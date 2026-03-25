"""Evaluate finding detection accuracy."""

from __future__ import annotations

import json
from pathlib import Path

from evals.scorers.finding_scorers import finding_category_match, severity_accuracy


def run_eval():
    """Run finding accuracy evaluation."""
    dataset_path = Path(__file__).parent / "datasets" / "finding_accuracy.json"
    dataset = json.loads(dataset_path.read_text())

    print(f"Running finding accuracy eval on {len(dataset)} samples...")
    # Placeholder: would invoke individual tools for each sample
    print("Eval framework ready. Connect to tool runners for full evaluation.")


if __name__ == "__main__":
    run_eval()
