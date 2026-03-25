"""Application settings using pydantic-settings with nested models."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ReviewSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="REVIEW_", extra="ignore")

    max_loc: int = 400
    max_retries: int = 2
    confidence_threshold: float = 0.4
    output_dir: str = "output"
    temp_clone_dir: str = "tmp_clones"


class LLMSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="OPENAI_", env_file=".env", extra="ignore")

    api_key: str = ""
    model: str = "gpt-4o"
    temperature: float = 0.0
    max_tokens: int = 4096
    request_timeout: int = 60


class LangSmithSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LANGSMITH_", extra="ignore")

    enabled: bool = False
    api_key: str = Field(default="", alias="LANGCHAIN_API_KEY")
    project: str = Field(default="codesentinel", alias="LANGCHAIN_PROJECT")
    tracing_v2: bool = Field(default=True, alias="LANGCHAIN_TRACING_V2")


class LangfuseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LANGFUSE_", extra="ignore")

    enabled: bool = False
    public_key: str = ""
    secret_key: str = ""
    host: str = "https://cloud.langfuse.com"


class HeliconeSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HELICONE_", extra="ignore")

    enabled: bool = False
    api_key: str = ""


class BraintrustSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="BRAINTRUST_", extra="ignore")

    enabled: bool = False
    api_key: str = ""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "codesentinel"
    log_level: str = "INFO"

    review: ReviewSettings = Field(default_factory=ReviewSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    langsmith: LangSmithSettings = Field(default_factory=LangSmithSettings)
    langfuse: LangfuseSettings = Field(default_factory=LangfuseSettings)
    helicone: HeliconeSettings = Field(default_factory=HeliconeSettings)
    braintrust: BraintrustSettings = Field(default_factory=BraintrustSettings)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
