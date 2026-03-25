"""File operations for test generation."""

from __future__ import annotations

from pathlib import Path

from loguru import logger


def write_test_file(path: str, content: str) -> str:
    """Write generated test code to a file."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")
    logger.info("Wrote test file: {}", path)
    return str(file_path)


def read_file(path: str) -> str:
    """Read a file and return its contents."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return file_path.read_text(encoding="utf-8")
