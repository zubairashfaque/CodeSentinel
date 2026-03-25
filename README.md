# CodeSentinel

**13 AI sentinels guarding your Python code — in parallel, in depth, and in seconds.**

Imagine submitting a pull request and having a team of 13 expert reviewers instantly analyze your code from every angle: style, security, performance, architecture, documentation, and even generate and run tests — all at once. That's what this system does. Built on LangGraph's directed acyclic graph (DAG) engine, it orchestrates specialized agents that fan out in parallel, converge their findings, and deliver a structured review with actionable feedback in Conventional Comments format.

---

## Table of Contents

1. [See It in Action](#see-it-in-action)
2. [Why This Project?](#why-this-project)
3. [System Overview](#system-overview)
4. [How It Works — The Complete Pipeline](#how-it-works--the-complete-pipeline)
5. [All 5 Execution Paths](#all-5-execution-paths)
6. [Meet the 13 Agents — In Detail](#meet-the-13-agents--in-detail)
   - [Agent 1: PR Intake](#agent-1-pr-intake)
   - [Agent 2: Style & Formatting](#agent-2-style--formatting)
   - [Agent 3: Docs & Types](#agent-3-docs--types)
   - [Agent 4: Static Analysis](#agent-4-static-analysis)
   - [Agent 5: Security](#agent-5-security)
   - [Agent 6: Performance](#agent-6-performance)
   - [Agent 7: Architecture](#agent-7-architecture)
   - [Agent 8: Test Planner](#agent-8-test-planner)
   - [Agent 9: Test Generator](#agent-9-test-generator)
   - [Agent 10: Test Executor](#agent-10-test-executor)
   - [Agent 11: Test Reporter](#agent-11-test-reporter)
   - [Agent 12: Test Quality Bridge](#agent-12-test-quality-bridge)
   - [Agent 13: Review Synthesis](#agent-13-review-synthesis)
7. [State Model — How Data Flows](#state-model--how-data-flows)
8. [Tools & Subprocess Runners](#tools--subprocess-runners)
9. [AST Visitors — Deep Pattern Detection](#ast-visitors--deep-pattern-detection)
10. [Features at a Glance](#features-at-a-glance)
11. [Quick Start](#quick-start)
12. [Configuration](#configuration)
13. [Observability — 4 Providers](#observability--4-providers)
14. [Streamlit Dashboard — UI Architecture](#streamlit-dashboard--ui-architecture)
15. [Project Structure](#project-structure)
16. [Technology Stack](#technology-stack)
17. [Testing](#testing)
18. [Evaluation Framework](#evaluation-framework)
19. [How to Update / Extend the Project](#how-to-update--extend-the-project)
20. [Contributing](#contributing)
21. [Author](#author)

---

## See It in Action

### Dashboard Overview
The Streamlit dashboard shows all 13 agents running in real time. The sidebar tracks each agent's status (running, clean, findings, error), while the main panel displays agent cards with finding counts and confidence scores.

![Dashboard Overview — agent status sidebar, progress tracking, agent result cards](docs/screenshots/dashboard-overview.png)

### Final Report
Once all agents finish, the system produces a verdict (approve, request changes, or escalate) along with a findings summary grouped by severity and detailed recommendations.

![Final Report — verdict banner, severity metrics, grouped findings](docs/screenshots/final-report.png)

### Findings Detail & Conventional Comments
Every finding includes the exact file and line number, a description of the issue, and a suggested fix. Agent summaries show what each reviewer concluded. All findings use the Conventional Comments format for easy integration with code review tools.

![Findings Detail — conventional comments with file references, agent summaries](docs/screenshots/findings-detail.png)

---

## Why This Project?

**The problem:** Manual code review is slow, inconsistent, and siloed. One reviewer might catch a security issue but miss a performance bottleneck. Another might focus on style but overlook missing test coverage. No single human reliably covers all dimensions of code quality in every review.

**The solution:** Thirteen specialized AI agents, each focused on a specific aspect of code quality, working in parallel on every pull request. Think of it like having a team of 13 expert reviewers who never get tired, never skip a category, and always apply the same standards — finishing in seconds instead of hours.

**What makes it different:**
- Not a single monolithic prompt — each agent has its own tools, context, and expertise
- Real subprocess tool execution (ruff, bandit, mypy, pytest) — not just LLM opinions
- Smart routing that skips unnecessary work (draft PRs, oversized diffs) and retries failures
- Full observability so you can trace exactly what each agent did and why

---

## System Overview

The system has 3 entry points, all converging on the same LangGraph pipeline:

```
┌─────────────────────────────────────────────────────────────────────┐
│                    MULTI-AGENT PR REVIEW SYSTEM                     │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │   CLI Local   │  │  CLI GitHub  │  │     Streamlit Web UI     │  │
│  │  (repo_path)  │  │  (pr_url)    │  │  (repo_path or pr_url)  │  │
│  └──────┬───────┘  └──────┬───────┘  └────────────┬─────────────┘  │
│         │                  │                        │                │
│         └──────────────────┼────────────────────────┘                │
│                            ▼                                        │
│              ┌──────────────────────────┐                           │
│              │       get_settings()     │ ◄── .env + YAML configs   │
│              └────────────┬─────────────┘                           │
│                           ▼                                         │
│              ┌──────────────────────────┐                           │
│              │ configure_observability() │ ◄── LangSmith / Langfuse │
│              └────────────┬─────────────┘    Helicone / Braintrust  │
│                           ▼                                         │
│              ┌──────────────────────────┐                           │
│              │  build_graph(settings,   │                           │
│              │      obs_manager)        │                           │
│              │  ┌────────────────────┐  │                           │
│              │  │ 12 LLMs created    │  │                           │
│              │  │ 13 nodes wired     │  │                           │
│              │  │ 3 conditional edges│  │                           │
│              │  └────────────────────┘  │                           │
│              └────────────┬─────────────┘                           │
│                           ▼                                         │
│              ┌──────────────────────────┐                           │
│              │ graph.invoke(state,      │                           │
│              │   config={callbacks})    │                           │
│              └────────────┬─────────────┘                           │
│                           ▼                                         │
│              ┌──────────────────────────┐                           │
│              │   FinalReport returned   │                           │
│              │   flush_callbacks()      │                           │
│              └──────────────────────────┘                           │
└─────────────────────────────────────────────────────────────────────┘
```

### Entry Points

| Entry Point | File | How to Run | Initial State |
|---|---|---|---|
| **CLI Local** | `examples/review_local_pr.py` | `python review_local_pr.py /path/to/repo` | `ReviewState(repo_path=path)` |
| **CLI GitHub** | `examples/review_github_pr.py` | `python review_github_pr.py <pr_url>` | `ReviewState(pr_url=url)` |
| **Streamlit UI** | `src/streamlit_app/app.py` | `streamlit run src/streamlit_app/app.py` | `ReviewState(repo_path=..., pr_url=...)` |

### Initialization Sequence

Every entry point follows the same 5-step startup:

```
Step 1 ──► get_settings()                  Loads .env + YAML, returns cached Settings
           │
Step 2 ──► configure_observability(settings)
           │  ├── setup_langsmith()        Sets LANGCHAIN_* env vars
           │  ├── setup_langfuse()         Creates CallbackHandler
           │  ├── setup_helicone()         Returns proxy base_url + headers
           │  └── setup_braintrust()       Returns proxy base_url + headers
           │
Step 3 ──► build_graph(settings, obs_manager)
           │  ├── create_llm() x 12       One ChatOpenAI per LLM-using node
           │  ├── create_*_node() x 13    Factory closures capturing LLM + settings
           │  ├── trace_node() x 13       Wraps each with timing/logging
           │  ├── graph.add_node() x 13   Register nodes in StateGraph
           │  ├── Wire edges + conditionals
           │  └── graph.compile()          Returns CompiledStateGraph
           │
Step 4 ──► graph.invoke(initial_state, config={callbacks})
           │
Step 5 ──► result["final_report"]          Extract FinalReport from terminal state
```

---

## How It Works — The Complete Pipeline

The review pipeline is a **directed acyclic graph (DAG)** — a workflow where tasks flow in one direction and can run in parallel when they don't depend on each other.

Here is the **complete DAG topology** showing every node, conditional route, and convergence point:

```
                            ┌───────────────────────┐
                            │        START          │
                            └───────────┬───────────┘
                                        │
                                        ▼
                            ┌───────────────────────┐
                            │      PR Intake        │
                            └───────────┬───────────┘
                                        │
                                        ▼
                           ┌─────────────────────────┐
                           │   route_after_intake     │
                           │  ┌───────────────────┐   │
                           │  │ is_draft? ──► yes ─┼──┼──► "short_circuit"
                           │  │ LOC>400?  ──► yes ─┼──┼──► "short_circuit"
                           │  │ else      ──► ─────┼──┼──► "continue"
                           │  └───────────────────┘   │
                           └──────┬──────────┬────────┘
                     short_circuit│          │continue
                                  │          │
              ┌───────────────────┘          ▼
              │                    ┌─────────────────────────────────┐
              │                    │     Fan-out: 7 parallel tracks   │
              │                    └─────────────────────────────────┘
              │                              │
              │         ┌────────────────────┼────────────────────┐
              │         │                    │                    │
              │    Track A (parallel)        │               Track B
              │         │                    │                    │
              │    ┌────┴────┐               │            ┌──────┴──────┐
              │    │ Style & │               │            │Test Planner │
              │    │Formatting│              │            └──────┬──────┘
              │    └────┬────┘               │                   │
              │    ┌────┴────┐               │                   ▼
              │    │ Docs &  │               │            ┌──────────────┐
              │    │ Types   │               │            │Test Generator│◄─┐
              │    └────┬────┘               │            └──────┬───────┘  │
              │    ┌────┴────┐               │                   │          │
              │    │ Static  │               │                   ▼          │
              │    │Analysis │               │       ┌─────────────────┐   │
              │    └────┬────┘               │       │route_after_test │   │
              │    ┌────┴────┐               │       │     gen         │   │
              │    │Security │               │       │ syntax_error &  │   │
              │    └────┬────┘               │       │ retries < 2?    │   │
              │    ┌────┴────┐               │       │ ├── yes: retry ─┼───┘
              │    │Perform- │               │       │ └── no: execute │
              │    │ ance    │               │       └────────┬────────┘
              │    └────┬────┘               │                │
              │    ┌────┴────┐               │                ▼
              │    │Archit-  │               │         ┌─────────────┐
              │    │ ecture  │               │         │Test Executor│
              │    └────┬────┘               │         └──────┬──────┘
              │         │                    │                │
              │         │                    │                ▼
              │         │                    │         ┌──────────────┐
              │         │                    │         │Test Reporter │
              │         │                    │         └──────┬───────┘
              │         │                    │                │
              │         └────────────────────┼────────────────┘
              │                              │
              │                              ▼
              │                    ┌─────────────────────┐
              │                    │  Test Quality Bridge │ ◄── All 7 edges
              │                    │   (convergence)      │     converge here
              │                    └─────────┬───────────┘
              │                              │
              │                              ▼
              │                    ┌──────────────────────┐
              │                    │ route_after_quality   │
              │                    │ quality_score < 0.4?  │
              │                    │ ├── yes: "escalate"   │
              │                    │ └── no: "synthesize"  │
              │                    └──────┬───────────────┘
              │                           │
              │                           │ (both paths lead here)
              └───────────────────────────┤
                                          ▼
                              ┌───────────────────────┐
                              │   Review Synthesis     │
                              └───────────┬───────────┘
                                          │
                                          ▼
                              ┌───────────────────────┐
                              │         END           │
                              └───────────────────────┘
```

### Step-by-Step Walkthrough

1. **PR Intake** — The gateway agent. Extracts metadata (title, author, LOC, files changed), parses the diff, reads file contents, and detects project configuration (pyproject.toml, pre-commit hooks, linter settings). If a GitHub URL was provided, it clones the repo first.

2. **Routing Decision** — The first conditional check. If the PR is a draft or exceeds 400 lines of code, the pipeline **short-circuits** directly to synthesis (skipping all analysis). This prevents wasting resources on work-in-progress or oversized diffs.

3. **Fan-out to 7 Parallel Tracks** — If the PR passes the intake check, the pipeline splits into 7 concurrent tracks:
   - **Track A** (6 agents in parallel): Style, Docs, Static Analysis, Security, Performance, Architecture
   - **Track B** (4 agents in sequence): Test Planner → Test Generator → Test Executor → Test Reporter

4. **Track A — Parallel Analysis** — All 6 analysis agents run simultaneously. Each has its own LLM instance, its own subprocess tools, and writes findings to a unique key in the shared state. LangGraph handles the parallelism automatically.

5. **Track B — Test Pipeline** — Runs sequentially because each step depends on the previous:
   - **Test Planner** creates a structured test plan from the code
   - **Test Generator** writes runnable pytest code from the plan
   - **Route Check**: If the generated code has syntax errors, it retries (up to 2 times)
   - **Test Executor** runs the tests via subprocess (no LLM — pure tool execution)
   - **Test Reporter** analyzes the results and produces diagnostics

6. **Convergence at Test Quality Bridge** — All 7 tracks (6 analysis + test reporter) feed into the convergence node. LangGraph's **barrier semantics** ensure this node only runs after ALL upstream nodes complete. It computes a unified quality score (0.0 to 1.0).

7. **Quality Routing** — If the quality score is below 0.4 (configurable), the review is **escalated** for human attention. Otherwise, it proceeds normally.

8. **Review Synthesis** — The final judge. Aggregates all findings, determines the verdict (approve / request_changes / escalate), generates Conventional Comments, and produces the final report.

---

## All 5 Execution Paths

The pipeline can take 5 different paths depending on the PR characteristics and analysis results:

### Path 1: Short-Circuit (Draft PR)

```
START ──► PR Intake ──► route_after_intake ──► Review Synthesis ──► END
                              │
                              └── metadata.is_draft == True
                                  (empty findings, verdict = APPROVE)
```

**Why:** Draft PRs are work-in-progress. Running full analysis would waste resources and produce irrelevant findings on incomplete code.

### Path 2: Short-Circuit (Large PR)

```
START ──► PR Intake ──► route_after_intake ──► Review Synthesis ──► END
                              │
                              └── LOC (added + removed) > 400
                                  (empty findings, verdict = APPROVE)
```

**Why:** Very large PRs are too broad for meaningful automated review. The system acknowledges this limitation and defers to human review.

### Path 3: Normal Flow (Happy Path)

```
START ──► PR Intake ──► fan-out to 7 agents ──► Test Quality ──► Review Synthesis ──► END
                        ├── 6 analysis agents (parallel)
                        └── test_planner → test_generator → test_executor → test_reporter
```

**Why:** The happy path. All tools run successfully, tests generate cleanly and pass, quality score is acceptable.

### Path 4: Normal Flow with Test Retry

```
START ──► PR Intake ──► fan-out ──► ...
                                    └── Test Generator ──► (syntax error detected)
                                            ▲                      │
                                            │ retries < 2          ▼
                                            └──────────── route_after_test_gen
                                                                   │
                                                              retries >= 2
                                                                   ▼
                                                            Test Executor ──► ...
```

**Why:** LLM-generated test code may have syntax errors. Retrying with the error message as context allows the LLM to self-correct. Maximum 2 retries prevents infinite loops.

### Path 5: Normal Flow with Escalation

```
... ──► Test Quality ──► route_after_quality ──► Review Synthesis ──► END
                              │
                              └── quality_score < 0.4
                                  (verdict = ESCALATE, escalations flagged)
```

**Why:** When the unified quality assessment is below 40%, the system flags the PR for human escalation rather than making an automated verdict.

### Routing Decision Trees

**`route_after_intake`:**

```
state.metadata.is_draft?
├── True  ──────────────────────────► "short_circuit"
└── False
    └── (loc_added + loc_removed) > 400?
        ├── True  ──────────────────► "short_circuit"
        └── False ──────────────────► "continue"
```

**`route_after_test_gen`:**

```
state.executor_results.syntax_error?
├── True
│   └── state.test_gen_retries < 2?
│       ├── True  ──────────────────► "retry"
│       └── False ──────────────────► "execute"
└── False ──────────────────────────► "execute"
```

**`route_after_quality`:**

```
state.test_assessment.quality_score < 0.4?
├── True  ──────────────────────────► "escalate"
└── False ──────────────────────────► "synthesize"
```

---

## Meet the 13 Agents — In Detail

### Quick Reference Table

| # | Agent | What It Checks | Tools Used | Confidence | LLM? |
|---|-------|---------------|------------|------------|------|
| 1 | PR Intake | Metadata, diff, config detection | git, file I/O | N/A | Yes |
| 2 | Style & Formatting | PEP 8, imports, formatting | ruff, black | 0.9 | Yes |
| 3 | Docs & Types | Docstrings, type hints | mypy, ruff D-rules, AST | 0.85 | Yes |
| 4 | Static Analysis | Bugs, complexity, dead code | ruff, pylint | 0.9 | Yes |
| 5 | Security | Vulnerabilities, unsafe deps | bandit, pip-audit | 0.85 | Yes |
| 6 | Performance | Algorithmic issues, race conditions | AST visitors | 0.75 | Yes |
| 7 | Architecture | Coupling, SRP, global state | AST visitors | 0.7 | Yes |
| 8 | Test Planner | Generates test plan | Pure LLM | N/A | Yes (structured) |
| 9 | Test Generator | Writes pytest code | file I/O | N/A | Yes |
| 10 | Test Executor | Runs tests, captures results | pytest | N/A | **No** |
| 11 | Test Reporter | Analyzes failures | Pure LLM | N/A | Yes (structured) |
| 12 | Test Quality Bridge | Unified quality score | Pure LLM | Dynamic | Yes (structured) |
| 13 | Review Synthesis | Verdict + final report | Pure LLM | N/A | Yes |

---

### Agent 1: PR Intake

> **The gateway.** Every review starts here — it extracts everything downstream agents need to do their work.

| Attribute | Value |
|---|---|
| **File** | `src/agents/pr_intake.py` |
| **State Reads** | `pr_url`, `repo_path` |
| **State Writes** | `metadata`, `diff`, `project_config`, `repo_path` |
| **Tools** | `clone_repo`, `extract_diff`, `get_changed_files`, `get_file_contents`, `get_loc_stats`, `detect_project_config` |

**Internal Flow:**

```
pr_intake_node(state)
    │
    ├── 1. Determine repo_path
    │      └── Use state.repo_path, or clone from pr_url
    │          └── clone_repo(pr_url, target_dir=settings.temp_clone_dir)
    │
    ├── 2. Extract diff and changed files
    │      ├── extract_diff(repo_path)          → raw_diff: str
    │      └── get_changed_files(repo_path)     → changed_files: list[str]
    │      (RuntimeError caught → empty fallback)
    │
    ├── 3. Filter to Python files only
    │      └── py_files = [f for f in changed_files if f.endswith(".py")]
    │
    ├── 4. Get file contents for Python files
    │      └── get_file_contents(repo_path, py_files) → dict[str, str]
    │
    ├── 5. Calculate LOC stats
    │      └── get_loc_stats(raw_diff) → (loc_added, loc_removed)
    │
    ├── 6. Detect project configuration
    │      └── detect_project_config(repo_path) → dict
    │          Checks for: pyproject.toml, .pre-commit-config.yaml,
    │          ruff.toml, .ruff.toml, mypy.ini, .mypy.ini
    │
    ├── 7. Build PRMetadata, DiffContext, ProjectConfig models
    │
    ├── 8. Optional LLM summary (if Python files and diff exist)
    │      ├── Truncate diff preview to 3000 chars
    │      ├── llm.invoke([system_prompt, human_message])
    │      └── Truncate response to 200 chars
    │      (Exception caught → falls back to metadata.title)
    │
    └── 9. Return state update dict
```

**System Prompt:**
```
You are a PR intake analyst. Given the PR diff and metadata, provide a
concise summary of what this PR does. Focus on:
1. The purpose/intent of the changes
2. Key files modified and why
3. Any potential risk areas
```

---

### Agent 2: Style & Formatting

> **The style cop.** Catches PEP 8 violations, import ordering issues, and formatting inconsistencies so human reviewers can focus on logic and design.

| Attribute | Value |
|---|---|
| **File** | `src/agents/style_formatting.py` |
| **State Reads** | `repo_path`, `metadata.files_changed` |
| **State Writes** | `agent_findings["style_formatting"]` |
| **Tools** | `run_ruff` (style rules), `check_black` |
| **Confidence** | 0.9 |

**Internal Flow:**

```
style_formatting_node(state)
    │
    ├── 1. Run ruff with style rules [E, W, F, I, UP, E711, E712]
    │      └── run_ruff(repo_path, rules=STYLE_RULES, changed_files)
    │
    ├── 2. Run black formatting check
    │      └── check_black(repo_path, changed_files)
    │
    ├── 3. Combine findings from both tools
    │
    ├── 4. If findings exist:
    │      ├── Truncate to first 20 findings for LLM prompt
    │      ├── llm.invoke() for summary
    │      └── (Exception caught → "Found N style issues")
    │
    └── 5. Return AgentFindings(confidence=0.9)
```

**Ruff Style Rules:**

| Rule Code | Category | What It Catches |
|---|---|---|
| `E` | PEP 8 errors | Whitespace, indentation |
| `W` | PEP 8 warnings | Deprecated features |
| `F` | Pyflakes | Unused imports, undefined names |
| `I` | isort | Import ordering violations |
| `UP` | pyupgrade | Python version upgrade opportunities |
| `E711` | Comparison | `== None` instead of `is None` |
| `E712` | Comparison | `== True` instead of `is True` |

---

### Agent 3: Docs & Types

> **The documentation guardian.** Combines three analysis approaches — ruff docstring rules, mypy strict type checking, and AST-based docstring detection — for comprehensive documentation and type safety coverage.

| Attribute | Value |
|---|---|
| **File** | `src/agents/docs_types.py` |
| **State Reads** | `repo_path`, `metadata.files_changed` |
| **State Writes** | `agent_findings["docs_types"]` |
| **Tools** | `run_ruff` (D rules), `run_mypy` (strict), `check_docstrings` (AST) |
| **Confidence** | 0.85 |

**Internal Flow:**

```
docs_types_node(state)
    │
    ├── 1. Run ruff with docstring rules [D]
    │      └── run_ruff(repo_path, rules=["D"], changed_files)
    │
    ├── 2. Run mypy in strict mode
    │      └── run_mypy(repo_path, changed_files)
    │
    ├── 3. AST docstring check on each changed file
    │      └── for file in changed_files:
    │              check_docstrings(os.path.join(repo_path, file))
    │
    ├── 4. Combine all findings (ruff + mypy + AST)
    │
    ├── 5. If findings exist:
    │      ├── Truncate to first 20 for LLM prompt
    │      └── llm.invoke() for summary
    │
    └── 6. Return AgentFindings(confidence=0.85)
```

---

### Agent 4: Static Analysis

> **The bug hunter.** Goes deeper than style — catches potential bugs, unnecessary complexity, and maintainability risks that surface-level linting misses.

| Attribute | Value |
|---|---|
| **File** | `src/agents/static_analysis.py` |
| **State Reads** | `repo_path`, `metadata.files_changed` |
| **State Writes** | `agent_findings["static_analysis"]` |
| **Tools** | `run_ruff` (B, C4, S, SIM rules), `run_pylint` |
| **Confidence** | 0.9 |

**Ruff Static Analysis Rules:**

| Rule Code | Category | What It Detects |
|---|---|---|
| `B` | flake8-bugbear | Likely bugs and design problems |
| `C4` | flake8-comprehensions | Unnecessary list/dict/set comprehensions |
| `S` | flake8-bandit | Security issues (via ruff) |
| `SIM` | flake8-simplify | Code simplification opportunities |

**Pylint Checks:**

| Check Code | Name | What It Detects |
|---|---|---|
| `W0603` | global-statement | Usage of `global` keyword |
| `W0612` | unused-variable | Variables assigned but never used |
| `W0611` | unused-import | Imported modules never used |
| `R0911` | too-many-return-statements | Functions with excessive returns |
| `R0912` | too-many-branches | Functions with excessive branching |

---

### Agent 5: Security

> **The security auditor.** Combines static application security testing (SAST) with dependency vulnerability scanning to catch both code-level and supply-chain security issues.

| Attribute | Value |
|---|---|
| **File** | `src/agents/security.py` |
| **State Reads** | `repo_path`, `metadata.files_changed` |
| **State Writes** | `agent_findings["security"]` |
| **Tools** | `run_bandit` (SAST), `run_pip_audit` (dependency vulns) |
| **Confidence** | 0.85 |

**Internal Flow:**

```
security_node(state)
    │
    ├── 1. Run Bandit SAST on changed files
    │      └── run_bandit(repo_path, changed_files) → list[Finding]
    │          (severity mapped from bandit: HIGH/MEDIUM/LOW)
    │
    ├── 2. Run pip-audit for dependency vulnerabilities
    │      └── run_pip_audit(repo_path) → list[Finding]
    │          (all dependency vulns marked Severity.HIGH)
    │
    ├── 3. Combine findings
    │
    ├── 4. If findings exist:
    │      ├── Truncate to first 20 for LLM prompt
    │      └── llm.invoke() for security assessment summary
    │
    └── 5. Return AgentFindings(confidence=0.85)
```

---

### Agent 6: Performance

> **The optimizer.** Uses custom AST visitors to detect algorithmic inefficiencies and concurrency hazards invisible to standard linters. Has the second-lowest confidence (0.75) because performance analysis is context-dependent.

| Attribute | Value |
|---|---|
| **File** | `src/agents/performance.py` |
| **State Reads** | `repo_path`, `metadata.files_changed`, `diff.file_contents` |
| **State Writes** | `agent_findings["performance"]` |
| **Tools** | `check_perf_patterns` (AST), `check_race_conditions` (AST) |
| **Confidence** | 0.75 (lowest among analysis agents) |

**Internal Flow:**

```
performance_node(state)
    │
    ├── 1. AST analysis on each changed file
    │      ├── check_perf_patterns(full_path) → list[Finding]
    │      │   ├── Detects: list comprehension in membership test (O(n))
    │      │   └── Detects: string concatenation in loop (O(n^2))
    │      │
    │      └── check_race_conditions(full_path) → list[Finding]
    │          └── Detects: threading without Lock()/RLock()
    │
    ├── 2. Extract code snippets for LLM context
    │      └── First 3 changed files x 2000 chars each
    │
    ├── 3. If code snippets exist:
    │      ├── Include tool findings count in prompt
    │      └── llm.invoke() with code context for optimization suggestions
    │
    └── 4. Return AgentFindings(confidence=0.75)
```

**Why confidence = 0.75:** Performance analysis depends heavily on context. A list membership test on a 3-element list is fine. The lower confidence ensures synthesis weighs these findings less heavily.

---

### Agent 7: Architecture

> **The design reviewer.** Detects structural problems that compound over time — overly long functions, global mutable state, and circular import risks. This is the only analysis agent that **always runs the LLM** (even with zero tool findings), because architecture assessment requires holistic understanding.

| Attribute | Value |
|---|---|
| **File** | `src/agents/architecture.py` |
| **State Reads** | `repo_path`, `metadata.files_changed`, `diff.raw_diff` |
| **State Writes** | `agent_findings["architecture"]` |
| **Tools** | `check_function_length` (max 50 lines), `check_global_mutable_state`, `check_circular_imports` |
| **Confidence** | 0.7 (lowest overall — architecture is inherently subjective) |

**Internal Flow:**

```
architecture_node(state)
    │
    ├── 1. AST analysis on each changed file
    │      ├── check_function_length(full_path, max_lines=50)
    │      │   └── Flags functions longer than 50 lines
    │      │
    │      ├── check_global_mutable_state(full_path)
    │      │   └── Flags module-level list, dict, set assignments
    │      │
    │      └── check_circular_imports(full_path)
    │          └── Flags imports inside function bodies
    │
    ├── 2. Always run LLM (not conditional on findings!)
    │      ├── Include changed files list
    │      ├── Include tool findings count
    │      └── Include diff preview (truncated to 3000 chars)
    │
    └── 3. Return AgentFindings(confidence=0.7)
```

**LLM System Prompt:**
```
You are a software architecture reviewer. Assess:
1. Code organization and modularity
2. Separation of concerns
3. Design pattern adherence
4. Coupling and cohesion
```

---

### Agent 8: Test Planner

> **The test strategist.** Analyzes changed code and creates a structured test plan before any code is generated. This structured approach produces more comprehensive coverage than directly asking an LLM to "write tests."

| Attribute | Value |
|---|---|
| **File** | `src/agents/test_planner.py` |
| **State Reads** | `metadata.files_changed`, `diff.file_contents` |
| **State Writes** | `test_plan` (TestPlan model) |
| **Tools** | None (pure LLM with structured output) |

**Internal Flow:**

```
test_planner_node(state)
    │
    ├── 1. Extract code snippets
    │      └── First 5 changed files x 3000 chars each
    │
    ├── 2. Build prompt with file contents
    │
    ├── 3. llm.with_structured_output(TestPlan).invoke()
    │      └── Forces response into TestPlan Pydantic model
    │      (Exception caught → TestPlan with only rationale)
    │
    └── 4. Return {"test_plan": TestPlan(...)}
```

**Example Output:**

```python
TestPlan(
    test_cases=[
        TestCase(name="test_validate_email_valid",
                 description="Happy path for email validation",
                 target_function="validate_email", test_type="unit"),
        TestCase(name="test_validate_email_empty",
                 description="Edge case: empty string input",
                 target_function="validate_email", test_type="edge_case"),
    ],
    rationale="Focus on input validation for the new API endpoint",
    coverage_targets=["src/api/validators.py"],
)
```

---

### Agent 9: Test Generator

> **The test writer.** Converts the structured test plan into runnable pytest code. Handles retry logic when generated code has syntax errors — on retry, it includes the error message so the LLM can self-correct.

| Attribute | Value |
|---|---|
| **File** | `src/agents/test_generator.py` |
| **State Reads** | `test_plan`, `metadata.files_changed`, `diff.file_contents`, `test_gen_retries`, `executor_results.output` |
| **State Writes** | `generated_test_code`, `test_gen_retries` |
| **Tools** | `write_test_file` (writes generated code to disk) |

**Internal Flow:**

```
test_generator_node(state)
    │
    ├── 1. Extract code snippets
    │      └── First 5 changed files x 3000 chars each
    │
    ├── 2. Build plan text from test_plan.test_cases
    │      └── Formatted list of test case names, descriptions, targets
    │
    ├── 3. Check retry context
    │      └── If test_gen_retries > 0:
    │           Append previous executor_results.output (2000 chars max)
    │           to LLM prompt: "Previous attempt had errors: ..."
    │
    ├── 4. llm.invoke() → raw Python code string
    │      (Exception caught → "# Minimal test\ndef test_placeholder(): pass")
    │
    ├── 5. Strip markdown fences if present
    │      └── Remove leading ```python and trailing ``` from LLM response
    │
    ├── 6. Write test file to disk
    │      └── write_test_file("tests/generated/test_generated.py", code)
    │
    └── 7. Return {"generated_test_code": code, "test_gen_retries": retries + 1}
```

**Retry Context Example — what the LLM sees on the second attempt:**
```
Previous attempt had errors:
FAILED tests/generated/test_generated.py::test_validate - IndentationError:
unexpected indent at line 15
```

---

### Agent 10: Test Executor

> **The test runner.** The **only agent without an LLM** — it is a pure tool executor. Runs the generated tests via subprocess, captures pass/fail counts, coverage percentages, and detects syntax errors that trigger the retry routing.

| Attribute | Value |
|---|---|
| **File** | `src/agents/test_executor.py` |
| **State Reads** | `repo_path` |
| **State Writes** | `executor_results` (ExecutorResults model) |
| **Tools** | `run_pytest(test_path, repo_path, randomly=False, coverage=True)` |
| **LLM** | **None** (only agent without an LLM) |

**Internal Flow:**

```
test_executor_node(state)
    │
    ├── 1. Build test path
    │      └── test_path = os.path.join(state.repo_path,
    │                          "tests/generated/test_generated.py")
    │
    ├── 2. Run pytest
    │      └── run_pytest(test_path, repo_path=state.repo_path,
    │                     randomly=False, coverage=True)
    │      (Exception caught → ExecutorResults(output=str(error)))
    │
    ├── 3. Log test metrics
    │      └── "Tests: {passed} passed, {failed} failed, {errors} errors"
    │
    └── 4. Return {"executor_results": ExecutorResults(...)}
```

**Example Output:**

```python
ExecutorResults(
    passed=8, failed=2, errors=0, skipped=1, total=11,
    coverage_pct=75.5,
    output="... pytest output (truncated to 5000 chars) ...",
    test_file="tests/generated/test_generated.py",
    syntax_error=False,
)
```

---

### Agent 11: Test Reporter

> **The test analyst.** Distills raw pytest output into structured diagnostics — which tests failed, why, what patterns emerge, and what should be improved. Uses structured LLM output to ensure consistent reporting.

| Attribute | Value |
|---|---|
| **File** | `src/agents/test_reporter.py` |
| **State Reads** | `executor_results` |
| **State Writes** | `test_diagnostic` (TestDiagnosticReport model) |
| **Tools** | None (pure LLM analysis with structured output) |

**Internal Flow:**

```
test_reporter_node(state)
    │
    ├── 1. Format executor results into human-readable text
    │      └── "Passed: 8, Failed: 2, Errors: 0, Coverage: 75.5%"
    │          + executor_results.output (truncated to 3000 chars)
    │
    ├── 2. llm.with_structured_output(TestDiagnosticReport).invoke()
    │      (Exception caught → TestDiagnosticReport(summary=...))
    │
    └── 3. Return {"test_diagnostic": TestDiagnosticReport(...)}
```

---

### Agent 12: Test Quality Bridge

> **The convergence node.** This is where all 7 parallel tracks meet. It reads findings from ALL analysis agents plus the test pipeline results, synthesizes a unified quality score, and drives the escalation routing decision.

| Attribute | Value |
|---|---|
| **File** | `src/agents/test_quality.py` |
| **State Reads** | `agent_findings` (all keys), `executor_results`, `test_diagnostic` |
| **State Writes** | `test_assessment` (UnifiedTestAssessment), `agent_findings["test_quality"]` |
| **Confidence** | **Dynamic** — set to `assessment.quality_score` |

**Internal Flow:**

```
test_quality_node(state)
    │
    ├── 1. Aggregate all agent findings
    │      └── for agent_name, findings in state.agent_findings.items():
    │              total_findings_count += len(findings.findings)
    │              agent_summary_text += f"{agent_name}: {findings.summary}"
    │
    ├── 2. Format test execution summary
    │      └── "Passed: {passed}, Failed: {failed}, Coverage: {coverage_pct}%"
    │
    ├── 3. Format test diagnostic summary
    │      └── Include test_diagnostic.summary
    │
    ├── 4. llm.with_structured_output(UnifiedTestAssessment).invoke()
    │      (Exception caught → quality_score=0.5)
    │
    ├── 5. Bridge to AgentFindings format
    │      └── Creates AgentFindings(
    │              agent_name="test_quality",
    │              summary=assessment.recommendations,
    │              confidence=assessment.quality_score  ◄── Dynamic!
    │          )
    │
    └── 6. Return {
              "test_assessment": assessment,
              "agent_findings": {..., "test_quality": agent_findings}
          }
```

**Why the dual-write?** The `test_quality` agent writes to BOTH `test_assessment` (for routing) AND `agent_findings["test_quality"]` (for synthesis). This ensures the synthesis agent treats it uniformly alongside other agents, while the routing function reads the structured assessment independently.

---

### Agent 13: Review Synthesis

> **The final judge.** Aggregates findings from all agents, determines the overall verdict, generates Conventional Comments for each significant finding, and produces the FinalReport returned to the caller.

| Attribute | Value |
|---|---|
| **File** | `src/agents/review_synthesis.py` |
| **State Reads** | `agent_findings` (all keys), `escalations`, `test_assessment` |
| **State Writes** | `final_report` (FinalReport model) |

**Verdict Logic Decision Tree:**

```
state.escalations is not empty?
├── True ─────────────────────────► Verdict.ESCALATE
└── False
    └── Any findings with Severity.CRITICAL or Severity.HIGH?
        ├── True ─────────────────► Verdict.REQUEST_CHANGES
        └── False ────────────────► Verdict.APPROVE
```

**Internal Flow:**

```
review_synthesis_node(state)
    │
    ├── 1. Collect all findings from agent_findings dict
    │      └── all_findings = flatten all AgentFindings.findings lists
    │
    ├── 2. Group findings by severity
    │      └── findings_by_severity = {
    │              "critical": [...], "high": [...],
    │              "medium": [...], "low": [...], "info": [...]
    │          }
    │
    ├── 3. Determine verdict
    │      ├── If escalations exist → ESCALATE
    │      ├── If critical/high findings → REQUEST_CHANGES
    │      └── Else → APPROVE
    │
    ├── 4. Build LLM prompt
    │      ├── Include verdict
    │      ├── Include agent summaries
    │      └── Top 5 findings per severity level
    │
    ├── 5. llm.invoke() for summary text
    │      (Exception caught → generic summary)
    │
    ├── 6. Generate Conventional Comments
    │      ├── Sort findings by severity (most severe first)
    │      ├── Take top 20 findings
    │      └── Map severity to label:
    │          ├── CRITICAL / HIGH → "issue"
    │          ├── MEDIUM / LOW   → "suggestion"
    │          └── INFO           → "nitpick"
    │
    ├── 7. Build agent_summaries dict
    │      └── {agent_name: findings.summary for each agent}
    │
    └── 8. Return {"final_report": FinalReport(
                verdict=..., summary=...,
                findings_by_severity=...,
                conventional_comments=[...],
                total_findings=len(all_findings),
                agent_summaries={...}
           )}
```

---

## State Model — How Data Flows

The `ReviewState` is the single Pydantic model that flows through the entire DAG. Each agent reads the fields it needs and writes its outputs back. Here's the complete state hierarchy:

```
ReviewState                                       src/graph/state.py
│
├── pr_url: str                                   Input: GitHub PR URL
├── repo_path: str                                Input: local repo path
│
├── metadata: PRMetadata
│   ├── url, number, title, author
│   ├── source_branch, target_branch
│   ├── loc_added, loc_removed
│   ├── files_changed: list[str]
│   └── is_draft: bool
│
├── diff: DiffContext
│   ├── raw_diff: str
│   ├── changed_files: list[dict]
│   └── file_contents: dict[str, str]
│
├── project_config: ProjectConfig
│   ├── has_pyproject, has_precommit
│   ├── linter_config: dict
│   └── python_version: str
│
├── agent_findings: dict[str, AgentFindings]      Parallel-safe via unique keys
│   │
│   └── AgentFindings
│       ├── agent_name: str
│       ├── findings: list[Finding]
│       │   └── Finding
│       │       ├── agent, severity, category
│       │       ├── file, line
│       │       ├── message, suggestion
│       ├── summary: str
│       └── confidence: float
│
├── test_plan: TestPlan
│   ├── test_cases: list[TestCase]
│   │   └── TestCase: name, description, target_function, test_type
│   ├── rationale: str
│   └── coverage_targets: list[str]
│
├── generated_test_code: str
│
├── executor_results: ExecutorResults
│   ├── passed, failed, errors, skipped, total
│   ├── coverage_pct: float
│   ├── output: str
│   ├── test_file: str
│   └── syntax_error: bool                        Drives retry routing
│
├── test_diagnostic: TestDiagnosticReport
│   ├── summary, failure_analysis, recommendations
│
├── test_assessment: UnifiedTestAssessment
│   ├── existing_coverage, generated_coverage
│   ├── quality_score: float                      Drives escalation routing
│   ├── gaps, recommendations
│
├── test_gen_retries: int                          Max 2
│
├── final_report: FinalReport
│   ├── verdict: APPROVE | REQUEST_CHANGES | ESCALATE
│   ├── summary: str
│   ├── findings_by_severity: dict[str, list[Finding]]
│   ├── conventional_comments: list[ConventionalComment]
│   │   └── ConventionalComment: label, severity, file, line, body
│   ├── total_findings: int
│   └── agent_summaries: dict[str, str]
│
├── workflow: WorkflowMetadata
│   ├── start_time, end_time, total_duration_s
│   ├── agents_executed: list[str]
│   └── short_circuited: bool
│
├── errors: list[str]                              Reducer: operator.add
└── escalations: list[Escalation]                  Reducer: operator.add
    └── Escalation: agent, reason, details
```

### State Field Lifecycle — Who Writes What, Who Reads It

| Field | Written By | Read By |
|---|---|---|
| `pr_url` | User input | `pr_intake` |
| `repo_path` | User / `pr_intake` | All analysis agents, `test_executor` |
| `metadata` | `pr_intake` | `route_after_intake`, all analysis agents, test pipeline, `review_synthesis` |
| `diff` | `pr_intake` | `docs_types`, `performance`, `architecture`, `test_planner`, `test_generator` |
| `project_config` | `pr_intake` | Available to all agents |
| `agent_findings[*]` | Each analysis agent | `test_quality`, `review_synthesis` |
| `test_plan` | `test_planner` | `test_generator` |
| `generated_test_code` | `test_generator` | `test_executor` |
| `executor_results` | `test_executor` | `route_after_test_gen`, `test_reporter`, `test_quality` |
| `test_diagnostic` | `test_reporter` | `test_quality` |
| `test_assessment` | `test_quality` | `route_after_quality`, `review_synthesis` |
| `test_gen_retries` | `test_generator` | `route_after_test_gen` |
| `final_report` | `review_synthesis` | Entry point (returned to caller) |
| `errors` | Any agent (reducer) | `review_synthesis` |
| `escalations` | Any agent (reducer) | `review_synthesis` |

### Parallel Safety Patterns

The system uses two patterns for safe concurrent state writes:

**1. Dict-based parallelism** — `agent_findings` uses a `dict[str, AgentFindings]`. Each parallel agent writes to a **unique key** (its own name), so no reducer is needed. This is lock-free by design.

**2. Reducer pattern** — `errors` and `escalations` use LangGraph's `Annotated` reducers:
```python
errors: Annotated[list[str], operator.add]           # Appends error strings
escalations: Annotated[list[Escalation], operator.add]  # Appends Escalation objects
```
When multiple agents write concurrently, LangGraph applies `operator.add` to merge the lists.

---

## Tools & Subprocess Runners

Every tool runner follows the same pattern: accept a repo path, run a subprocess command, parse the output into `Finding` objects.

### Master Tool Table

| Tool | File | Subprocess Command | Timeout | Used By |
|---|---|---|---|---|
| `clone_repo` | `tools/git_ops.py` | `git clone --depth 50 --branch {branch}` | 120s | PR Intake |
| `extract_diff` | `tools/git_ops.py` | `git diff {base}...{head}` | 60s | PR Intake |
| `get_changed_files` | `tools/git_ops.py` | `git diff --name-only {base}...{head}` | 30s | PR Intake |
| `get_file_contents` | `tools/git_ops.py` | (file I/O) | N/A | PR Intake |
| `get_loc_stats` | `tools/git_ops.py` | (string parsing) | N/A | PR Intake |
| `detect_project_config` | `tools/git_ops.py` | (path checks) | N/A | PR Intake |
| `run_ruff` | `tools/ruff_runner.py` | `ruff check --output-format json [--select {rules}]` | 60s | Style, Docs, Static |
| `check_black` | `tools/black_runner.py` | `black --check --diff` | 60s | Style |
| `run_mypy` | `tools/mypy_runner.py` | `mypy --strict --no-error-summary --show-column-numbers` | 120s | Docs & Types |
| `run_pylint` | `tools/pylint_runner.py` | `pylint --output-format json2 [--enable {checks}]` | 60s | Static Analysis |
| `run_bandit` | `tools/bandit_runner.py` | `bandit -f json -r` | 60s | Security |
| `run_pip_audit` | `tools/pip_audit_runner.py` | `pip-audit --format json --strict` | 120s | Security |
| `run_pytest` | `tools/pytest_runner.py` | `python -m pytest {path} -v --tb=short [--cov]` | 120s | Test Executor |
| `write_test_file` | `tools/file_ops.py` | (file I/O) | N/A | Test Generator |
| `read_file` | `tools/file_ops.py` | (file I/O) | N/A | Utility |

### Ruff Runner Detail Flow

```
run_ruff(repo_path, rules=None, changed_files=None, timeout=60)
    │
    ├── Build command: ["ruff", "check", "--output-format", "json"]
    │   ├── If rules: add ["--select", ",".join(rules)]
    │   └── If changed_files: append file paths, else "."
    │
    ├── subprocess.run(cmd, capture_output=True, text=True, timeout=60, cwd=repo_path)
    │
    ├── Parse JSON stdout
    │   └── For each violation:
    │       Finding(
    │           agent="ruff",
    │           severity=_map_severity(code),  # E→MEDIUM, F→HIGH, etc.
    │           category=code,                 # e.g., "E501", "F401"
    │           file=filename,
    │           line=location.row,
    │           message=message,
    │           suggestion=fix.message or ""
    │       )
    │
    └── Return list[Finding]
```

### Pytest Runner Detail Flow

```
run_pytest(test_path, repo_path=None, randomly=True, coverage=True, timeout=120)
    │
    ├── Build command: ["python", "-m", "pytest", test_path, "-v", "--tb=short"]
    │   ├── If randomly: add ["-p", "randomly"]
    │   └── If coverage: add ["--cov", "--cov-report", "json:cov_report.json"]
    │
    ├── subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=cwd)
    │
    ├── Parse output with regex: r"(\d+) (passed|failed|error|skipped)"
    │
    ├── Check for syntax errors: "SyntaxError" or "IndentationError" in output
    │
    ├── Parse coverage from cov_report.json if exists
    │   └── totals.percent_covered → coverage_pct
    │
    └── Return ExecutorResults(
            passed, failed, errors, skipped, total,
            coverage_pct, output[:5000], test_file, syntax_error
        )
```

### Severity Mapping

**Ruff Code → Severity:**

| Rule Prefix | Severity | Example |
|---|---|---|
| `F` (Pyflakes) | HIGH | Undefined name, unused import |
| `B` (bugbear) | HIGH | Likely bugs |
| `S` (bandit) | HIGH | Security issues |
| `E` (PEP 8) | MEDIUM | Whitespace, indentation |
| `C4` (comprehensions) | MEDIUM | Unnecessary comprehensions |
| `W` (warnings) | LOW | Deprecated features |
| `I` (isort) | LOW | Import order |
| `UP` (pyupgrade) | LOW | Version upgrades |
| `SIM` (simplify) | LOW | Simplification opportunities |
| `D` (docstyle) | LOW | Docstring issues |
| (unknown) | INFO | Everything else |

**Pylint Type → Severity:**

| Type | Severity |
|---|---|
| `fatal` | CRITICAL |
| `error` | HIGH |
| `warning` | MEDIUM |
| `refactor` | LOW |
| `convention` | LOW |

**Bandit Level → Severity:**

| Level | Severity |
|---|---|
| `HIGH` | HIGH |
| `MEDIUM` | MEDIUM |
| `LOW` | LOW |

---

## AST Visitors — Deep Pattern Detection

The system includes 6 custom AST (Abstract Syntax Tree) visitor functions that detect patterns invisible to standard linters. These analyze the actual Python code structure, not just text patterns.

**File:** `src/tools/ast_visitors.py` (209 lines)

### Visitor Functions Overview

| Function | Pattern Detected | Severity | Used By |
|---|---|---|---|
| `check_function_length` | Functions > 50 lines | MEDIUM | Architecture |
| `check_docstrings` | Missing public function docstrings | LOW | Docs & Types |
| `check_global_mutable_state` | Module-level `list`, `dict`, `set` | MEDIUM | Architecture |
| `check_perf_patterns` | List-in-membership, string concat in loop | MEDIUM / LOW | Performance |
| `check_race_conditions` | `threading` without `Lock()`/`RLock()` | HIGH | Performance |
| `check_circular_imports` | Imports inside function bodies | LOW | Architecture |

### Pattern 1: Function Length (`check_function_length`)

Walks the AST for `FunctionDef` and `AsyncFunctionDef` nodes. Flags functions with body length exceeding `max_lines` (default 50).

```python
# This triggers a MEDIUM finding:
def overly_long_handler():    # line 10
    # ... 60+ lines of code
    pass                       # line 72
# → "Function 'overly_long_handler' is 62 lines (max 50)"
```

### Pattern 2: Missing Docstrings (`check_docstrings`)

Checks public functions (names not starting with `_`) for docstrings. A docstring is an `ast.Expr` containing an `ast.Constant` as the first body element.

```python
# This triggers a LOW finding:
def public_api_function(x):    # No docstring!
    return x + 1
# → "Function 'public_api_function' missing docstring"
```

### Pattern 3: Global Mutable State (`check_global_mutable_state`)

Finds module-level `ast.Assign` nodes where the value is `ast.List`, `ast.Dict`, or `ast.Set`. Skips private variables (starting with `_`).

```python
CACHE = {}          # Mutable dict at module level → MEDIUM finding
_internal = []      # Skipped (private)
MAX_SIZE = 100      # Skipped (not a mutable type)
```

### Pattern 4: Performance Anti-Patterns (`check_perf_patterns`)

**Sub-pattern A — List comprehension in membership test:**
```python
# O(n) on every check → MEDIUM finding:
if x in [item.name for item in items]:
    pass
# Suggestion: Use a set comprehension or precompute
```

**Sub-pattern B — String concatenation in loop:**
```python
# O(n^2) string building → LOW finding:
result = ""
for item in items:
    result += str(item)
# Suggestion: Use "".join() or list append
```

### Pattern 5: Race Conditions (`check_race_conditions`)

Reads raw source text and checks if `import threading` appears without `Lock()` or `RLock()`. This is a HIGH severity finding.

```python
import threading

def worker():
    global counter
    counter += 1    # Race condition: no lock protection!
# → "Threading used without Lock()/RLock() — potential race condition"
```

### Pattern 6: Circular Imports (`check_circular_imports`)

Detects `import` and `from ... import` statements inside function bodies — a common workaround for circular dependencies.

```python
def process():
    from myapp.models import User    # Import inside function → LOW finding
    return User.objects.all()
# → "Import inside function body (possible circular dependency workaround)"
```

---

## Features at a Glance

- **Parallel Execution** — 7 tracks run concurrently after PR intake, powered by LangGraph's fan-out topology with barrier semantics at convergence
- **Conventional Comments** — All findings use the [Conventional Comments](https://conventionalcomments.org/) format (`suggestion`, `issue`, `nitpick`, `praise`, `thought`, `todo`) for GitHub/GitLab integration
- **5 Execution Paths** — Short-circuit (draft), short-circuit (large PR), normal flow, test gen retry, and quality escalation
- **3 Conditional Routes** — `route_after_intake`, `route_after_test_gen`, `route_after_quality` — each with clear decision trees
- **Live Streaming Dashboard** — Streamlit UI with real-time agent status, DAG visualization, and interactive findings drill-down
- **4 Observability Providers** — LangSmith, Langfuse, Helicone, and Braintrust — enable any combination
- **57 Unit Tests** — Comprehensive suite covering routing, state models, agents, tools, and AST visitors
- **Real Tool Execution** — Agents run actual linters, type checkers, security scanners, and test suites via subprocess
- **6 Custom AST Visitors** — Deep pattern detection for performance, architecture, and documentation issues
- **Structured LLM Outputs** — Test Planner, Test Reporter, and Test Quality use `with_structured_output()` for guaranteed Pydantic model responses
- **12 Dedicated LLMs** — Each LLM-using agent gets its own `ChatOpenAI` instance with observability context

---

## Quick Start

### Prerequisites

- Python 3.10+
- [Poetry](https://python-poetry.org/) 2.0+
- An OpenAI API key (GPT-4o recommended)

### Installation

```bash
cd 11-multi-agent-pr-review
poetry install

# Set up environment variables
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### Usage

There are three ways to run a review:

**1. Review a local repository (CLI):**
```bash
poetry run python examples/review_local_pr.py /path/to/your/repo
```

**2. Review a GitHub pull request (CLI):**
```bash
poetry run python examples/review_github_pr.py https://github.com/owner/repo/pull/123
```

**3. Launch the interactive dashboard:**
```bash
poetry run streamlit run src/streamlit_app/app.py
```

### Run Tests

```bash
poetry run pytest tests/unit/ -v          # 57 unit tests
poetry run pytest tests/integration/ -v   # End-to-end graph test
poetry run pytest --cov=src              # With coverage report
```

---

## Configuration

All settings are managed through environment variables loaded from a `.env` file, with optional YAML overrides via Hydra.

### Complete Settings Tree

```
Settings                                          src/config/settings.py
├── app_name: str = "multi-agent-pr-review"
├── log_level: str = "INFO"
│
├── review: ReviewSettings
│   ├── max_loc: int = 400          ◄── REVIEW_MAX_LOC
│   ├── max_retries: int = 2        ◄── REVIEW_MAX_RETRIES
│   ├── confidence_threshold: 0.4   ◄── REVIEW_CONFIDENCE_THRESHOLD
│   ├── output_dir: str = "output"  ◄── REVIEW_OUTPUT_DIR
│   └── temp_clone_dir: "tmp_clones"◄── REVIEW_TEMP_CLONE_DIR
│
├── llm: LLMSettings
│   ├── api_key: str               ◄── OPENAI_API_KEY
│   ├── model: str = "gpt-4o"     ◄── OPENAI_MODEL
│   ├── temperature: float = 0.0  ◄── OPENAI_TEMPERATURE
│   ├── max_tokens: int = 4096    ◄── OPENAI_MAX_TOKENS
│   └── request_timeout: int = 60 ◄── OPENAI_REQUEST_TIMEOUT
│
├── langsmith: LangSmithSettings
│   ├── enabled: bool = False      ◄── LANGSMITH_ENABLED
│   ├── api_key: str               ◄── LANGCHAIN_API_KEY
│   ├── project: str               ◄── LANGCHAIN_PROJECT
│   └── tracing_v2: bool = True    ◄── LANGCHAIN_TRACING_V2
│
├── langfuse: LangfuseSettings
│   ├── enabled: bool = False      ◄── LANGFUSE_ENABLED
│   ├── public_key: str            ◄── LANGFUSE_PUBLIC_KEY
│   ├── secret_key: str            ◄── LANGFUSE_SECRET_KEY
│   └── host: str                  ◄── LANGFUSE_HOST
│
├── helicone: HeliconeSettings
│   ├── enabled: bool = False      ◄── HELICONE_ENABLED
│   └── api_key: str               ◄── HELICONE_API_KEY
│
└── braintrust: BraintrustSettings
    ├── enabled: bool = False      ◄── BRAINTRUST_ENABLED
    └── api_key: str               ◄── BRAINTRUST_API_KEY
```

### Environment Variables Reference

**Required:**

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *(required)* | Your OpenAI API key |

**LLM Settings (optional):**

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_MODEL` | `gpt-4o` | Model to use for all 12 LLM agents |
| `OPENAI_TEMPERATURE` | `0.0` | Sampling temperature (0 = deterministic) |
| `OPENAI_MAX_TOKENS` | `4096` | Maximum tokens per LLM response |
| `OPENAI_REQUEST_TIMEOUT` | `60` | Request timeout in seconds |

**Review Settings (optional):**

| Variable | Default | Description |
|----------|---------|-------------|
| `REVIEW_MAX_LOC` | `400` | LOC threshold — PRs above this are short-circuited |
| `REVIEW_MAX_RETRIES` | `2` | Max retries for test code generation on syntax errors |
| `REVIEW_CONFIDENCE_THRESHOLD` | `0.4` | Quality score below this triggers escalation |
| `REVIEW_OUTPUT_DIR` | `output` | Directory for review output files |
| `REVIEW_TEMP_CLONE_DIR` | `tmp_clones` | Directory for cloned repos |

**Observability (all optional):**

| Variable | Default | Description |
|----------|---------|-------------|
| `LANGSMITH_ENABLED` | `false` | Enable LangSmith tracing |
| `LANGCHAIN_API_KEY` | | LangSmith API key |
| `LANGCHAIN_PROJECT` | `multi-agent-pr-review` | LangSmith project name |
| `LANGCHAIN_TRACING_V2` | `true` | Enable v2 tracing format |
| `LANGFUSE_ENABLED` | `false` | Enable Langfuse tracing |
| `LANGFUSE_PUBLIC_KEY` | | Langfuse public key |
| `LANGFUSE_SECRET_KEY` | | Langfuse secret key |
| `LANGFUSE_HOST` | `https://cloud.langfuse.com` | Langfuse server URL |
| `HELICONE_ENABLED` | `false` | Enable Helicone proxy |
| `HELICONE_API_KEY` | | Helicone API key |
| `BRAINTRUST_ENABLED` | `false` | Enable Braintrust tracing |
| `BRAINTRUST_API_KEY` | | Braintrust API key |

### YAML Configuration (Hydra)

| File | Purpose | Key Fields |
|---|---|---|
| `conf/config.yaml` | Root config | `defaults`, `app_name`, `log_level` |
| `conf/llm/openai.yaml` | OpenAI LLM config | `model`, `temperature`, `max_tokens` |
| `conf/llm/azure_openai.yaml` | Azure OpenAI config | Same + `azure_endpoint`, `api_version` |
| `conf/review/default.yaml` | Default review profile | `max_loc: 400`, `max_retries: 2`, `confidence_threshold: 0.4` |
| `conf/review/strict.yaml` | Strict review profile | `max_loc: 200`, `max_retries: 3`, `confidence_threshold: 0.6` |

---

## Observability — 4 Providers

The system supports 4 observability providers that can be enabled independently or together. Each uses a different integration mechanism.

### Provider Architecture

```
configure_observability(settings: Settings)
    │
    ├── LangSmith enabled?
    │   └── YES → setup_langsmith(settings.langsmith)
    │              ├── Set LANGCHAIN_TRACING_V2 env var
    │              ├── Set LANGCHAIN_API_KEY env var
    │              └── Set LANGCHAIN_PROJECT env var
    │              (Mechanism: environment variables — automatic LangChain integration)
    │
    ├── Langfuse enabled?
    │   └── YES → setup_langfuse(settings.langfuse)
    │              └── Create LangfuseCallbackHandler(public_key, secret_key, host)
    │              (Mechanism: LangChain callback handler — injected into LLM calls)
    │              → Added to manager.callbacks
    │
    ├── Helicone enabled?
    │   └── YES → setup_helicone(settings.helicone)
    │              └── Return {base_url: "https://oai.helicone.ai/v1",
    │                          default_headers: {"Helicone-Auth": "Bearer ..."}}
    │              (Mechanism: OpenAI proxy — replaces base_url)
    │              → Merged into manager.llm_kwargs
    │
    └── Braintrust enabled?
        └── YES → setup_braintrust(settings.braintrust)
                   └── Return {base_url: "https://api.braintrust.dev/v1/proxy",
                               default_headers: {"Authorization": "Bearer ..."}}
                   (Mechanism: OpenAI proxy — replaces base_url)
                   → Merged into manager.llm_kwargs
                   NOTE: Helicone takes precedence if both enabled
```

### Provider Comparison

| Provider | Mechanism | Best For | Conflict |
|---|---|---|---|
| **LangSmith** | Environment variables (automatic) | Debugging prompt chains, LLM I/O | None — works alongside all others |
| **Langfuse** | Callback handler | Cost tracking, latency, prompt versioning | None — callback-based |
| **Helicone** | OpenAI proxy (base_url) | Request analytics, rate limits, caching | Takes precedence over Braintrust |
| **Braintrust** | OpenAI proxy (base_url) | Eval framework, A/B testing prompts | Skipped if Helicone enabled |

### Callback Lifecycle

```
Phase 1: Creation
    configure_observability() → ObservabilityManager(callbacks=[langfuse_handler])

Phase 2: Injection
    graph.invoke(state, config={"callbacks": get_callbacks(manager)})

Phase 3: Propagation
    Each node receives config via LangGraph's internal propagation
    └── LLM calls automatically include callbacks

Phase 4: Event Capture
    LangfuseCallbackHandler captures:
    ├── on_llm_start (model, prompt)
    ├── on_llm_end (response, tokens)
    ├── on_llm_error (exception)
    └── on_chain_start / on_chain_end

Phase 5: Flush
    flush_callbacks(manager)
    └── langfuse.flush()  # Send buffered events to server
```

### LLM Creation with Observability

Each of the 12 LLM instances is created with full observability context:

```python
create_llm(settings, manager, node_name="") → ChatOpenAI
    │
    ├── Base kwargs from settings.llm:
    │   model, temperature, max_tokens, api_key, request_timeout
    │
    ├── Merge manager.llm_kwargs (proxy base_url + headers)
    │
    ├── If Helicone enabled and node_name provided:
    │   └── default_headers["Helicone-Session-Name"] = node_name
    │       (Enables per-agent session tracking in Helicone dashboard)
    │
    └── Return ChatOpenAI(**kwargs)
```

---

## Streamlit Dashboard — UI Architecture

### UI Layout

```
┌──────────────────────────────────────────────────────────────────────┐
│  Multi-Agent PR Review System                                        │
│  AI-powered code review for Python pull requests                     │
├────────────┬─────────────────────────────────────────────────────────┤
│  SIDEBAR   │                    MAIN AREA                            │
│            │                                                         │
│ Config:    │  ┌─────────────────────┐  ┌─────────────────────────┐  │
│ [Default▾] │  │ Local Repo Path     │  │ GitHub PR URL           │  │
│            │  │ /path/to/repo       │  │ https://github.com/...  │  │
│ Agents:    │  └─────────────────────┘  └─────────────────────────┘  │
│ - Style    │                                                         │
│ - Docs     │  ┌─────────────────────────────────────────────────┐   │
│ - Static   │  │            [  Start Review  ]                   │   │
│ - Security │  └─────────────────────────────────────────────────┘   │
│ - Perf     │                                                         │
│ - Arch     │  ┌──────────────────────────────────────────────────┐  │
│ - Tests(4) │  │ Verdict: APPROVE / REQUEST_CHANGES / ESCALATE    │  │
│ - Quality  │  ├──────┬──────┬──────┬──────┐                      │  │
│ - Synthesis│  │ Total│Agents│Crit. │ High │                      │  │
│            │  │  12  │  8   │  0   │  2   │                      │  │
│            │  ├──────┴──────┴──────┴──────┘                      │  │
│            │  │ Summary: The PR introduces...                     │  │
│            │  │                                                    │  │
│            │  │ > CRITICAL (0)                                    │  │
│            │  │ v HIGH (2)       ◄── auto-expanded               │  │
│            │  │   [bandit] auth.py:42 — Hardcoded password       │  │
│            │  │ > MEDIUM (5)                                      │  │
│            │  │ > LOW (3)                                         │  │
│            │  │                                                    │  │
│            │  │ Conventional Comments: ...                        │  │
│            │  │ > Agent Summaries                                 │  │
│            │  └──────────────────────────────────────────────────┘  │
└────────────┴─────────────────────────────────────────────────────────┘
```

### UI Components

| Component | File | Purpose |
|---|---|---|
| **Main App** | `streamlit_app/app.py` | Page config, input handling, graph execution |
| **Agent Cards** | `components/agent_cards.py` | Status indicators (running/done/error), finding counts |
| **DAG View** | `components/dag_view.py` | Live Graphviz visualization with status colors |
| **Report View** | `components/report_view.py` | Verdict display, severity-grouped findings, comments |
| **Finding Enrichment** | `components/finding_enrichment.py` | Detailed finding drill-down with code context |
| **Styles** | `components/styles.py` | CSS injection, status color definitions |

### Verdict Color Mapping

| Verdict | Color |
|---|---|
| `APPROVE` | Green |
| `REQUEST_CHANGES` | Orange |
| `ESCALATE` | Red |

### DAG Status Colors

| Status | Meaning | Color |
|---|---|---|
| `inactive` | Not yet started | Gray |
| `running` | Currently executing | Blue (with highlighted border) |
| `done_clean` | Completed, no findings | Green |
| `done_findings` | Completed, has findings | Orange |
| `error` | Failed during execution | Red |

### User Flow

1. User enters a local repository path OR a GitHub PR URL (or both)
2. Clicks "Start Review" button
3. Spinner displays: "Running multi-agent review..."
4. System initializes: `get_settings()` → `configure_observability()` → `build_graph()`
5. Graph invoked with callbacks
6. Results displayed: verdict banner → metrics → findings by severity → comments → agent summaries
7. `critical` and `high` severity sections auto-expand; others collapsed by default

---

## Project Structure

```
11-multi-agent-pr-review/                           (3,706 lines Python)
│
├── conf/                                            YAML configuration
│   ├── config.yaml                                  Root config
│   ├── llm/
│   │   ├── openai.yaml                              OpenAI settings
│   │   └── azure_openai.yaml                        Azure OpenAI settings
│   └── review/
│       ├── default.yaml                             Default review profile
│       └── strict.yaml                              Strict review profile
│
├── docs/
│   ├── SYSTEM_ARCHITECTURE.md                       Detailed architecture docs
│   └── screenshots/                                 Dashboard screenshots
│
├── evals/                                           Evaluation framework
│   ├── eval_finding_accuracy.py                     Finding detection eval
│   ├── eval_review_quality.py                       Review quality eval
│   ├── datasets/
│   │   ├── finding_accuracy.json                    3 test cases
│   │   └── review_quality.json                      2 test cases
│   └── scorers/
│       ├── finding_scorers.py                       Category + severity scoring
│       └── review_scorers.py                        Verdict + count scoring
│
├── examples/                                        Entry points
│   ├── review_local_pr.py                           CLI: local repo review
│   └── review_github_pr.py                          CLI: GitHub PR review
│
├── src/
│   ├── agents/                                      13 agent implementations
│   │   ├── pr_intake.py                      113 lines  Gateway agent
│   │   ├── style_formatting.py                70 lines  PEP 8, ruff, black
│   │   ├── docs_types.py                      76 lines  Docstrings, mypy
│   │   ├── static_analysis.py                 70 lines  Bugs, complexity
│   │   ├── security.py                        65 lines  Bandit, pip-audit
│   │   ├── performance.py                     78 lines  AST patterns
│   │   ├── architecture.py                    79 lines  Coupling, SRP
│   │   ├── test_planner.py                    62 lines  Test plan generation
│   │   ├── test_generator.py                  90 lines  Pytest code generation
│   │   ├── test_executor.py                   46 lines  Test execution (no LLM)
│   │   ├── test_reporter.py                   59 lines  Result analysis
│   │   ├── test_quality.py                    89 lines  Convergence + scoring
│   │   └── review_synthesis.py               141 lines  Verdict + final report
│   │
│   ├── config/
│   │   └── settings.py                        80 lines  Pydantic settings
│   │
│   ├── graph/
│   │   ├── builder.py                        196 lines  DAG construction
│   │   ├── routing.py                         44 lines  3 routing functions
│   │   └── state.py                          170 lines  15 Pydantic models
│   │
│   ├── observability/
│   │   ├── __init__.py                       153 lines  Manager + create_llm
│   │   ├── providers.py                       67 lines  4 provider setups
│   │   ├── callbacks.py                       33 lines  Composite callbacks
│   │   └── tracing.py                         31 lines  Node trace decorator
│   │
│   ├── streamlit_app/
│   │   ├── app.py                            142 lines  Main application
│   │   └── components/
│   │       ├── agent_cards.py                           Agent status cards
│   │       ├── dag_view.py                              Graphviz DAG render
│   │       ├── report_view.py                           Final report display
│   │       ├── finding_enrichment.py                    Finding drill-down
│   │       └── styles.py                                CSS + status colors
│   │
│   └── tools/                                 10 tool modules
│       ├── git_ops.py                         94 lines  Git operations
│       ├── ruff_runner.py                     77 lines  Fast linter
│       ├── black_runner.py                    55 lines  Formatter check
│       ├── mypy_runner.py                     58 lines  Type checker
│       ├── pylint_runner.py                   61 lines  Advanced linter
│       ├── bandit_runner.py                   59 lines  Security scanner
│       ├── pip_audit_runner.py                50 lines  Dependency audit
│       ├── pytest_runner.py                   76 lines  Test execution
│       ├── ast_visitors.py                   209 lines  6 AST visitors
│       └── file_ops.py                        24 lines  File I/O utils
│
├── tests/                                     57 unit + 1 integration
│   ├── conftest.py                           145 lines  Shared fixtures
│   ├── unit/
│   │   ├── test_routing.py                              Routing logic
│   │   ├── test_state.py                                State models
│   │   ├── test_settings.py                             Configuration
│   │   ├── test_agents_style.py                         Style agent
│   │   ├── test_agents_security.py                      Security agent
│   │   ├── test_agents_synthesis.py                     Synthesis agent
│   │   ├── test_tools_ruff.py                           Ruff runner
│   │   ├── test_tools_git_ops.py                        Git operations
│   │   └── test_tools_ast.py                            AST visitors
│   └── integration/
│       └── test_graph_e2e.py                            End-to-end pipeline
│
├── pyproject.toml                             Poetry dependencies
├── .env.example                               Environment template
└── .gitignore
```

---

## Technology Stack

| Tool | Purpose | Version |
|------|---------|---------|
| **LangGraph** | Agent orchestration & DAG execution | ^0.4.0 |
| **LangChain** | LLM framework & prompt management | ^0.3.0 |
| **LangChain-OpenAI** | OpenAI model integration | ^0.3.0 |
| **LangChain-Community** | Community integrations | ^0.3.0 |
| **Pydantic** | State models & data validation | ^2.6.0 |
| **Pydantic-Settings** | Environment-based configuration | ^2.2.0 |
| **Streamlit** | Interactive dashboard UI | ^1.32.0 |
| **Graphviz** | DAG visualization in dashboard | ^0.20 |
| **GitPython** | Git operations (clone, diff, log) | ^3.1.40 |
| **Loguru** | Structured logging | ^0.7.2 |
| **python-dotenv** | Environment variable loading | ^1.0.0 |
| **ruff** | Fast Python linter | >=0.4.0 |
| **black** | Code formatter | ^24.1.0 |
| **mypy** | Static type checker | ^1.8.0 |
| **pylint** | Advanced Python linter | ^3.0.0 |
| **bandit** | Security vulnerability scanner (SAST) | ^1.7.0 |
| **pip-audit** | Dependency vulnerability scanner | ^2.7.0 |
| **pytest** | Test framework | ^8.0.0 |
| **pytest-cov** | Coverage reporting | ^4.1.0 |
| **pytest-mock** | Mocking utilities | ^3.12.0 |
| **pytest-randomly** | Randomized test order | ^3.15.0 |
| **LangSmith** | LangChain-native tracing | ^0.3.0 |
| **Langfuse** | LLM observability platform | ^2.0.0 |
| **Braintrust** | Eval framework with proxy | >=0.0.100 |
| **AutoEvals** | Auto-evaluation framework | >=0.0.60 |

---

## Testing

The project has **57 unit tests** across 9 test files, plus 1 end-to-end integration test.

### What's Tested

| Test File | Coverage Area | Key Assertions |
|-----------|--------------|----------------|
| `test_routing.py` | All 3 routing functions | Short-circuit triggers, retry thresholds, escalation boundary |
| `test_state.py` | ReviewState model | Reducer merging, dict-based parallelism, model defaults |
| `test_settings.py` | Configuration loading | Env var mapping, defaults, nested settings |
| `test_agents_style.py` | Style & formatting agent | Output structure, finding format, confidence value |
| `test_agents_security.py` | Security agent | Bandit + pip-audit findings, severity mapping |
| `test_agents_synthesis.py` | Review synthesis | Verdict logic, comment generation, report structure |
| `test_tools_ruff.py` | Ruff runner | JSON parsing, severity mapping, file filtering |
| `test_tools_git_ops.py` | Git operations | Diff extraction, LOC stats, config detection |
| `test_tools_ast.py` | AST visitors | All 6 patterns, edge cases, parse failures |

### Integration Test

`test_graph_e2e.py` — Builds and invokes the complete graph with a test repository, verifying that all 13 nodes execute and produce a valid `FinalReport`.

### Running Tests

```bash
# All unit tests (57 tests)
poetry run pytest tests/unit/ -v

# End-to-end integration test (requires OpenAI key)
poetry run pytest tests/integration/ -v

# With coverage report
poetry run pytest --cov=src

# Run a specific test file
poetry run pytest tests/unit/test_routing.py -v

# Run tests matching a pattern
poetry run pytest tests/unit/ -v -k "test_short_circuit"
```

---

## Evaluation Framework

The project includes a scaffolded evaluation framework in `evals/` for systematic quality measurement.

### Scorer Functions

| Scorer | What It Measures | Output |
|---|---|---|
| `finding_category_match` | Intersection of detected vs. expected finding categories | 0.0 - 1.0 |
| `severity_accuracy` | Whether findings have correct severity levels | 0.0 - 1.0 |
| `verdict_accuracy` | Binary: did the verdict match? | 0.0 or 1.0 |
| `findings_count_accuracy` | Whether finding count falls in expected range | 0.0 or 1.0 |

### Status

The evaluation framework is **scaffolded but not yet wired up**. The `run_eval()` functions load datasets and reference scorers but do not yet invoke the graph. To activate, import `graph.invoke()` per sample and map outputs to scorer format.

---

## How to Update / Extend the Project

### Adding a New Agent

1. **Create the agent file** at `src/agents/your_agent.py` following the factory pattern:

   ```python
   # src/agents/your_agent.py
   def create_your_agent_node(llm, review_settings):
       def your_agent_node(state: ReviewState) -> dict:
           # Run tools, call LLM, produce findings
           findings = [Finding(agent="your_agent", severity=Severity.MEDIUM, ...)]
           return {"agent_findings": {"your_agent": AgentFindings(
               agent_name="your_agent", findings=findings,
               summary="...", confidence=0.85
           )}}
       return your_agent_node
   ```

2. **Register the node** in `src/graph/builder.py`:
   - Import your factory function
   - Create an LLM: `your_llm = create_llm(settings, obs_manager, node_name="your_agent")`
   - Wrap with tracing: `your_agent = trace_node("your_agent")(create_your_agent_node(your_llm, review))`
   - Add to graph: `graph.add_node("your_agent", your_agent)`

3. **Wire the edges** — decide where in the DAG your agent fits:
   - Parallel with Track A: add to `_fan_out_after_intake` return list + add edge to `test_quality`
   - Sequential in Track B: add edges to/from adjacent nodes

4. **Update the UI**:
   - Add display name to `NODE_LABELS` in `dag_view.py`
   - Add to `EDGES` list
   - Update rank groupings if needed
   - Add to agent card display in `agent_cards.py`

5. **Add enrichment** — if your agent has a new finding category, add it to `finding_enrichment.py`

### Adding a New Tool Runner

1. **Create the runner** at `src/tools/your_tool_runner.py`:

   ```python
   def run_your_tool(repo_path: str, changed_files: list[str] | None = None) -> list[Finding]:
       result = subprocess.run(["your-tool", ...], capture_output=True, text=True)
       # Parse output into Finding objects
       return findings
   ```

2. **Return `list[Finding]`** matching the `Finding` model from `src/graph/state.py`
3. **Import and use** in the relevant agent file

### Modifying the Pipeline

- **Change DAG topology**: Edit `src/graph/builder.py` — add/remove nodes, modify `_fan_out_after_intake`, change edge connections
- **Change routing logic**: Edit `src/graph/routing.py` — modify thresholds, add new routing conditions
- **Update DAG visualization**: Edit `dag_view.py` — update `EDGES`, `NODE_LABELS`, and rank groupings

### Adding an Observability Provider

1. Add settings fields in `src/config/settings.py` (follow the `*Settings` class pattern)
2. Add a `setup_your_provider()` function in `src/observability/providers.py`
3. Wire it into the `ObservabilityManager` in `src/observability/__init__.py`

### UI Customization

- **Global styles**: `components/styles.py` — CSS injection, status colors
- **DAG colors**: `dag_view.py` — `STATUS_COLORS` dict
- **Report layout**: `report_view.py` — verdict display, findings tables
- **Agent cards**: `agent_cards.py` — card rendering, status indicators

### Running Tests

```bash
poetry run pytest tests/unit/ -v          # 57 unit tests
poetry run pytest tests/integration/ -v   # E2E graph test
poetry run pytest --cov=src              # With coverage
```

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make your changes and add tests
4. Run the test suite: `poetry run pytest tests/unit/ -v`
5. Commit with a descriptive message: `git commit -m "Add your-feature: brief description"`
6. Push and open a pull request

---

## Author

**Zubair Ashfaque** — [@zubairashfaque](https://github.com/zubairashfaque)

Part of the [GitHubProject](https://zubairashfaque.github.io/) portfolio — a collection of production-grade data science, machine learning, and AI projects.
