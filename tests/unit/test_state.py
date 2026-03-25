"""Tests for the state models."""

import operator

from src.graph.state import (
    AgentFindings,
    ConventionalComment,
    DiffContext,
    Escalation,
    ExecutorResults,
    FinalReport,
    Finding,
    PRMetadata,
    ProjectConfig,
    ReviewState,
    Severity,
    TestCase,
    TestDiagnosticReport,
    TestPlan,
    UnifiedTestAssessment,
    Verdict,
    WorkflowMetadata,
)


class TestSeverityEnum:
    def test_severity_values(self):
        assert Severity.CRITICAL == "critical"
        assert Severity.HIGH == "high"
        assert Severity.MEDIUM == "medium"
        assert Severity.LOW == "low"
        assert Severity.INFO == "info"


class TestVerdictEnum:
    def test_verdict_values(self):
        assert Verdict.APPROVE == "approve"
        assert Verdict.REQUEST_CHANGES == "request_changes"
        assert Verdict.ESCALATE == "escalate"


class TestPRMetadata:
    def test_defaults(self):
        meta = PRMetadata()
        assert meta.url == ""
        assert meta.number == 0
        assert meta.files_changed == []
        assert meta.is_draft is False

    def test_populated(self):
        meta = PRMetadata(
            url="https://github.com/test/repo/pull/1",
            number=1,
            title="Test PR",
            loc_added=100,
            loc_removed=50,
            files_changed=["a.py", "b.py"],
        )
        assert meta.number == 1
        assert len(meta.files_changed) == 2


class TestFinding:
    def test_defaults(self):
        f = Finding()
        assert f.agent == ""
        assert f.severity == Severity.INFO
        assert f.line == 0

    def test_populated(self):
        f = Finding(
            agent="ruff",
            severity=Severity.HIGH,
            category="B001",
            file="test.py",
            line=42,
            message="Bug found",
        )
        assert f.agent == "ruff"
        assert f.severity == Severity.HIGH


class TestReviewState:
    def test_defaults(self):
        state = ReviewState()
        assert state.pr_url == ""
        assert state.repo_path == ""
        assert state.agent_findings == {}
        assert state.errors == []
        assert state.escalations == []
        assert state.test_gen_retries == 0

    def test_populated(self, sample_state):
        assert sample_state.metadata.number == 1
        assert len(sample_state.diff.file_contents) == 2

    def test_finding_accumulation(self):
        findings = AgentFindings(
            agent_name="test",
            findings=[Finding(agent="test", message="issue")],
            summary="1 issue",
        )
        state = ReviewState(agent_findings={"test": findings})
        assert "test" in state.agent_findings
        assert len(state.agent_findings["test"].findings) == 1


class TestExecutorResults:
    def test_defaults(self):
        r = ExecutorResults()
        assert r.passed == 0
        assert r.total == 0
        assert r.syntax_error is False

    def test_populated(self):
        r = ExecutorResults(passed=5, failed=1, total=6, coverage_pct=80.0)
        assert r.passed == 5
        assert r.coverage_pct == 80.0


class TestFinalReport:
    def test_defaults(self):
        report = FinalReport()
        assert report.verdict == Verdict.APPROVE
        assert report.total_findings == 0

    def test_with_findings(self):
        report = FinalReport(
            verdict=Verdict.REQUEST_CHANGES,
            total_findings=5,
            summary="Issues found",
        )
        assert report.verdict == Verdict.REQUEST_CHANGES
