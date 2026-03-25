"""Integration test for the full graph (import-only, no LLM calls)."""

from unittest.mock import MagicMock, patch


class TestGraphImport:
    def test_state_import(self):
        from src.graph.state import ReviewState
        state = ReviewState()
        assert state.pr_url == ""

    def test_settings_import(self):
        from src.config.settings import get_settings
        settings = get_settings()
        assert settings.app_name == "codesentinel"

    def test_routing_import(self):
        from src.graph.routing import (
            route_after_intake,
            route_after_quality,
            route_after_test_gen,
        )
        assert callable(route_after_intake)
        assert callable(route_after_quality)
        assert callable(route_after_test_gen)
