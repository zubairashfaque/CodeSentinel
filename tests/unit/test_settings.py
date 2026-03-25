"""Tests for settings configuration."""

from src.config.settings import (
    LLMSettings,
    ReviewSettings,
    Settings,
    get_settings,
)


class TestReviewSettings:
    def test_defaults(self):
        s = ReviewSettings()
        assert s.max_loc == 400
        assert s.max_retries == 2
        assert s.confidence_threshold == 0.4

class TestLLMSettings:
    def test_defaults(self):
        s = LLMSettings()
        assert s.model == "gpt-4o"
        assert s.temperature == 0.0
        assert s.max_tokens == 4096


class TestSettings:
    def test_defaults(self):
        s = Settings()
        assert s.app_name == "codesentinel"
        assert s.log_level == "INFO"


class TestGetSettings:
    def test_returns_settings(self):
        s = get_settings()
        assert isinstance(s, Settings)
