"""Pydantic state models for the LangGraph review pipeline."""

from __future__ import annotations

import operator
from enum import Enum
from typing import Annotated, Any

from pydantic import BaseModel, Field


def _merge_dicts(left: dict, right: dict) -> dict:
    """Merge two dicts, with right overwriting overlapping keys."""
    merged = left.copy()
    merged.update(right)
    return merged


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Verdict(str, Enum):
    APPROVE = "approve"
    REQUEST_CHANGES = "request_changes"
    ESCALATE = "escalate"


class PRMetadata(BaseModel):
    url: str = ""
    number: int = 0
    title: str = ""
    author: str = ""
    source_branch: str = ""
    target_branch: str = ""
    loc_added: int = 0
    loc_removed: int = 0
    files_changed: list[str] = Field(default_factory=list)
    is_draft: bool = False


class DiffContext(BaseModel):
    raw_diff: str = ""
    changed_files: list[dict[str, Any]] = Field(default_factory=list)
    file_contents: dict[str, str] = Field(default_factory=dict)


class ProjectConfig(BaseModel):
    has_pyproject: bool = False
    has_precommit: bool = False
    linter_config: dict[str, Any] = Field(default_factory=dict)
    python_version: str = ""


class Finding(BaseModel):
    agent: str = ""
    severity: Severity = Severity.INFO
    category: str = ""
    file: str = ""
    line: int = 0
    message: str = ""
    suggestion: str = ""


class AgentFindings(BaseModel):
    agent_name: str = ""
    findings: list[Finding] = Field(default_factory=list)
    summary: str = ""
    confidence: float = 1.0


class TestCase(BaseModel):
    name: str = ""
    description: str = ""
    target_function: str = ""
    test_type: str = ""  # unit, integration, edge_case


class TestPlan(BaseModel):
    test_cases: list[TestCase] = Field(default_factory=list)
    rationale: str = ""
    coverage_targets: list[str] = Field(default_factory=list)


class ExecutorResults(BaseModel):
    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0
    total: int = 0
    coverage_pct: float = 0.0
    output: str = ""
    test_file: str = ""
    syntax_error: bool = False


class TestDiagnosticReport(BaseModel):
    summary: str = ""
    failure_analysis: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class UnifiedTestAssessment(BaseModel):
    existing_coverage: float = 0.0
    generated_coverage: float = 0.0
    quality_score: float = 0.0
    gaps: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class ConventionalComment(BaseModel):
    label: str = ""  # suggestion, issue, nitpick, praise, thought, todo
    severity: Severity = Severity.INFO
    file: str = ""
    line: int = 0
    body: str = ""


class FinalReport(BaseModel):
    verdict: Verdict = Verdict.APPROVE
    summary: str = ""
    findings_by_severity: dict[str, list[Finding]] = Field(default_factory=dict)
    conventional_comments: list[ConventionalComment] = Field(default_factory=list)
    total_findings: int = 0
    agent_summaries: dict[str, str] = Field(default_factory=dict)


class Escalation(BaseModel):
    agent: str = ""
    reason: str = ""
    details: str = ""


class WorkflowMetadata(BaseModel):
    start_time: str = ""
    end_time: str = ""
    total_duration_s: float = 0.0
    agents_executed: list[str] = Field(default_factory=list)
    short_circuited: bool = False


class ReviewState(BaseModel):
    """Main state flowing through the LangGraph review pipeline."""

    # Input
    pr_url: str = ""
    repo_path: str = ""

    # PR Intake output
    metadata: PRMetadata = Field(default_factory=PRMetadata)
    diff: DiffContext = Field(default_factory=DiffContext)
    project_config: ProjectConfig = Field(default_factory=ProjectConfig)

    # Agent findings (each agent writes to unique key; reducer merges parallel writes)
    agent_findings: Annotated[dict[str, AgentFindings], _merge_dicts] = Field(default_factory=dict)

    # Test pipeline
    test_plan: TestPlan = Field(default_factory=TestPlan)
    generated_test_code: str = ""
    executor_results: ExecutorResults = Field(default_factory=ExecutorResults)
    test_diagnostic: TestDiagnosticReport = Field(default_factory=TestDiagnosticReport)
    test_assessment: UnifiedTestAssessment = Field(default_factory=UnifiedTestAssessment)
    test_gen_retries: int = 0

    # Final output
    final_report: FinalReport = Field(default_factory=FinalReport)

    # Workflow tracking
    workflow: WorkflowMetadata = Field(default_factory=WorkflowMetadata)

    # Error and escalation tracking (reducer pattern for LangGraph)
    errors: Annotated[list[str], operator.add] = Field(default_factory=list)
    escalations: Annotated[list[Escalation], operator.add] = Field(default_factory=list)
