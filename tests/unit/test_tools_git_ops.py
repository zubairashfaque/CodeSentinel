"""Tests for git operations tools."""

from unittest.mock import MagicMock, patch

from src.tools.git_ops import get_loc_stats, detect_project_config


class TestGetLocStats:
    def test_empty_diff(self):
        added, removed = get_loc_stats("")
        assert added == 0
        assert removed == 0

    def test_additions_only(self):
        diff = "+line1\n+line2\n+line3\n"
        added, removed = get_loc_stats(diff)
        assert added == 3
        assert removed == 0

    def test_removals_only(self):
        diff = "-line1\n-line2\n"
        added, removed = get_loc_stats(diff)
        assert added == 0
        assert removed == 2

    def test_mixed_diff(self):
        diff = "--- a/file.py\n+++ b/file.py\n+added\n-removed\n context\n"
        added, removed = get_loc_stats(diff)
        assert added == 1
        assert removed == 1

    def test_ignores_diff_headers(self):
        diff = "--- a/file.py\n+++ b/file.py\n"
        added, removed = get_loc_stats(diff)
        assert added == 0
        assert removed == 0


class TestDetectProjectConfig:
    def test_detects_pyproject(self, tmp_path):
        (tmp_path / "pyproject.toml").write_text("[tool.poetry]")
        result = detect_project_config(str(tmp_path))
        assert result["has_pyproject"] is True
        assert result["has_precommit"] is False

    def test_no_config_files(self, tmp_path):
        result = detect_project_config(str(tmp_path))
        assert result["has_pyproject"] is False
        assert result["has_precommit"] is False
