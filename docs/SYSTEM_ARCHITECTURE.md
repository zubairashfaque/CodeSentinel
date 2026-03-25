# CodeSentinel — System Architecture

> Comprehensive documentation of every component, agent, tool, state model,
> and data flow in the CodeSentinel pipeline. This document covers
> the full LangGraph DAG with 13 specialized agents, 10 tool modules,
> 4 observability providers, and 3 entry points.

---

## Table of Contents

1. [System Overview & Entry Points](#1-system-overview--entry-points)
2. [Settings & Environment Variables](#2-settings--environment-variables)
3. [State Models](#3-state-models)
4. [Graph Builder (`build_graph`)](#4-graph-builder-build_graph)
5. [DAG Topology & Routing Logic](#5-dag-topology--routing-logic)
6. [Agent Nodes — Part 1: Intake & Analysis](#6-agent-nodes--part-1-intake--analysis)
7. [Agent Nodes — Part 2: Test Pipeline](#7-agent-nodes--part-2-test-pipeline)
8. [Agent Node — Part 3: Synthesis](#8-agent-node--part-3-synthesis)
9. [Tools & Subprocess Runners](#9-tools--subprocess-runners)
10. [AST Visitors Deep Dive](#10-ast-visitors-deep-dive)
11. [Observability System](#11-observability-system)
12. [Streamlit UI](#12-streamlit-ui)
13. [Evaluation Framework](#13-evaluation-framework)
14. [Complete File Map](#14-complete-file-map)
15. [Dependency & Prerequisites Chain](#15-dependency--prerequisites-chain)
16. [End-to-End Runtime Data Flow](#16-end-to-end-runtime-data-flow)

---

## 1. System Overview & Entry Points

### High-Level Architecture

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

### Entry Point Details

| Entry Point | File | Invocation | Initial State | Output |
|---|---|---|---|---|
| **CLI Local** | `examples/review_local_pr.py:16-49` | `python review_local_pr.py <path>` | `ReviewState(repo_path=path)` | Stdout: verdict + comments |
| **CLI GitHub** | `examples/review_github_pr.py:15-43` | `python review_github_pr.py <url>` | `ReviewState(pr_url=url)` | Stdout: verdict + comments |
| **Streamlit UI** | `src/streamlit_app/app.py:20-81` | `streamlit run app.py` | `ReviewState(repo_path=..., pr_url=...)` | Dashboard: metrics + findings |

### Initialization Sequence

Every entry point follows the same 5-step initialization:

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
           │  ├── create_llm() × 12       One ChatOpenAI per LLM-using node
           │  ├── create_*_node() × 13    Factory closures capturing LLM + settings
           │  ├── trace_node() × 13       Wraps each with timing/logging
           │  ├── graph.add_node() × 13   Register nodes in StateGraph
           │  ├── Wire edges + conditionals
           │  └── graph.compile()          Returns CompiledStateGraph
           │
Step 4 ──► graph.invoke(initial_state, config={callbacks})
           │
Step 5 ──► result["final_report"]          Extract FinalReport from terminal state
```

---

## 2. Settings & Environment Variables

### Complete Settings Tree

```
Settings                                     src/config/settings.py:63-74
├── app_name: str = "multi-agent-pr-review"
├── log_level: str = "INFO"
│
├── review: ReviewSettings                   src/config/settings.py:11-18
│   ├── max_loc: int = 400          ◄────── REVIEW_MAX_LOC
│   ├── max_retries: int = 2        ◄────── REVIEW_MAX_RETRIES
│   ├── confidence_threshold: float = 0.4 ◄─ REVIEW_CONFIDENCE_THRESHOLD
│   ├── output_dir: str = "output"   ◄────── REVIEW_OUTPUT_DIR
│   └── temp_clone_dir: str = "tmp_clones" ◄ REVIEW_TEMP_CLONE_DIR
│
├── llm: LLMSettings                        src/config/settings.py:21-28
│   ├── api_key: str = ""            ◄────── OPENAI_API_KEY
│   ├── model: str = "gpt-4o"       ◄────── OPENAI_MODEL
│   ├── temperature: float = 0.0    ◄────── OPENAI_TEMPERATURE
│   ├── max_tokens: int = 4096      ◄────── OPENAI_MAX_TOKENS
│   └── request_timeout: int = 60   ◄────── OPENAI_REQUEST_TIMEOUT
│
├── langsmith: LangSmithSettings             src/config/settings.py:31-37
│   ├── enabled: bool = False        ◄────── LANGSMITH_ENABLED
│   ├── api_key: str = ""            ◄────── LANGCHAIN_API_KEY
│   ├── project: str = "multi-agent-pr-review" ◄── LANGCHAIN_PROJECT
│   └── tracing_v2: bool = True      ◄────── LANGCHAIN_TRACING_V2
│
├── langfuse: LangfuseSettings               src/config/settings.py:40-46
│   ├── enabled: bool = False        ◄────── LANGFUSE_ENABLED
│   ├── public_key: str = ""         ◄────── LANGFUSE_PUBLIC_KEY
│   ├── secret_key: str = ""         ◄────── LANGFUSE_SECRET_KEY
│   └── host: str = "https://cloud.langfuse.com" ◄── LANGFUSE_HOST
│
├── helicone: HeliconeSettings               src/config/settings.py:49-53
│   ├── enabled: bool = False        ◄────── HELICONE_ENABLED
│   └── api_key: str = ""            ◄────── HELICONE_API_KEY
│
└── braintrust: BraintrustSettings           src/config/settings.py:56-60
    ├── enabled: bool = False        ◄────── BRAINTRUST_ENABLED
    └── api_key: str = ""            ◄────── BRAINTRUST_API_KEY
```

### `.env` File Mapping

**Required:**
```
OPENAI_API_KEY=sk-proj-...          # OpenAI API key (mandatory for LLM calls)
```

**LLM Tuning (optional):**
```
OPENAI_MODEL=gpt-4o                 # Model name (default: gpt-4o)
OPENAI_TEMPERATURE=0.0              # Sampling temperature (default: 0.0)
OPENAI_MAX_TOKENS=4096              # Max output tokens (default: 4096)
OPENAI_REQUEST_TIMEOUT=60           # Request timeout in seconds (default: 60)
```

**Review Settings (optional):**
```
REVIEW_MAX_LOC=400                  # LOC threshold for short-circuit (default: 400)
REVIEW_MAX_RETRIES=2                # Max test generation retries (default: 2)
REVIEW_CONFIDENCE_THRESHOLD=0.4     # Quality score escalation threshold (default: 0.4)
```

**Observability (optional, enable any combination):**
```
LANGSMITH_ENABLED=true              # Enable LangSmith tracing
LANGCHAIN_API_KEY=ls-...            # LangSmith API key
LANGCHAIN_PROJECT=multi-agent-pr-review

LANGFUSE_ENABLED=true               # Enable Langfuse tracking
LANGFUSE_PUBLIC_KEY=pk-...
LANGFUSE_SECRET_KEY=sk-...
LANGFUSE_HOST=https://cloud.langfuse.com

HELICONE_ENABLED=true               # Enable Helicone proxy
HELICONE_API_KEY=sk-hel-...

BRAINTRUST_ENABLED=true             # Enable Braintrust proxy
BRAINTRUST_API_KEY=sk-bt-...
```

### YAML Configuration Files

| File | Purpose | Key Fields |
|---|---|---|
| `conf/config.yaml` | Hydra root config | `defaults: [llm: openai, review: default]`, `app_name`, `log_level` |
| `conf/llm/openai.yaml` | OpenAI LLM config | `model: gpt-4o`, `temperature: 0.0`, `max_tokens: 4096` |
| `conf/llm/azure_openai.yaml` | Azure OpenAI config | Same + `azure_endpoint`, `api_version` |
| `conf/review/default.yaml` | Default review profile | `max_loc: 400`, `max_retries: 2`, `confidence_threshold: 0.4` |
| `conf/review/strict.yaml` | Strict review profile | `max_loc: 200`, `max_retries: 3`, `confidence_threshold: 0.6` |

---

## 3. State Models

### State Model Hierarchy

```
ReviewState                                  src/graph/state.py:139-170
│
├── pr_url: str                              Input: GitHub PR URL
├── repo_path: str                           Input: local repo path
│
├── metadata: PRMetadata                     src/graph/state.py:26-36
│   ├── url: str
│   ├── number: int
│   ├── title: str
│   ├── author: str
│   ├── source_branch: str
│   ├── target_branch: str
│   ├── loc_added: int
│   ├── loc_removed: int
│   ├── files_changed: list[str]
│   └── is_draft: bool
│
├── diff: DiffContext                        src/graph/state.py:39-42
│   ├── raw_diff: str
│   ├── changed_files: list[dict[str, Any]]
│   └── file_contents: dict[str, str]
│
├── project_config: ProjectConfig            src/graph/state.py:45-49
│   ├── has_pyproject: bool
│   ├── has_precommit: bool
│   ├── linter_config: dict[str, Any]
│   └── python_version: str
│
├── agent_findings: dict[str, AgentFindings] src/graph/state.py:151-152
│   │
│   └── AgentFindings                        src/graph/state.py:62-66
│       ├── agent_name: str
│       ├── findings: list[Finding]
│       │   │
│       │   └── Finding                      src/graph/state.py:52-59
│       │       ├── agent: str
│       │       ├── severity: Severity
│       │       ├── category: str
│       │       ├── file: str
│       │       ├── line: int
│       │       ├── message: str
│       │       └── suggestion: str
│       │
│       ├── summary: str
│       └── confidence: float
│
├── test_plan: TestPlan                      src/graph/state.py:76-79
│   ├── test_cases: list[TestCase]
│   │   │
│   │   └── TestCase                         src/graph/state.py:69-73
│   │       ├── name: str
│   │       ├── description: str
│   │       ├── target_function: str
│   │       └── test_type: str               "unit" | "integration" | "edge_case"
│   │
│   ├── rationale: str
│   └── coverage_targets: list[str]
│
├── generated_test_code: str
│
├── executor_results: ExecutorResults        src/graph/state.py:82-91
│   ├── passed: int
│   ├── failed: int
│   ├── errors: int
│   ├── skipped: int
│   ├── total: int
│   ├── coverage_pct: float
│   ├── output: str
│   ├── test_file: str
│   └── syntax_error: bool
│
├── test_diagnostic: TestDiagnosticReport    src/graph/state.py:94-97
│   ├── summary: str
│   ├── failure_analysis: list[str]
│   └── recommendations: list[str]
│
├── test_assessment: UnifiedTestAssessment   src/graph/state.py:100-105
│   ├── existing_coverage: float
│   ├── generated_coverage: float
│   ├── quality_score: float                 0.0-1.0 (triggers escalation < 0.4)
│   ├── gaps: list[str]
│   └── recommendations: list[str]
│
├── test_gen_retries: int                    Retry counter (max 2)
│
├── final_report: FinalReport                src/graph/state.py:116-122
│   ├── verdict: Verdict
│   ├── summary: str
│   ├── findings_by_severity: dict[str, list[Finding]]
│   ├── conventional_comments: list[ConventionalComment]
│   │   │
│   │   └── ConventionalComment              src/graph/state.py:108-113
│   │       ├── label: str                   "suggestion" | "issue" | "nitpick"
│   │       ├── severity: Severity
│   │       ├── file: str
│   │       ├── line: int
│   │       └── body: str
│   │
│   ├── total_findings: int
│   └── agent_summaries: dict[str, str]
│
├── workflow: WorkflowMetadata               src/graph/state.py:131-137
│   ├── start_time: str
│   ├── end_time: str
│   ├── total_duration_s: float
│   ├── agents_executed: list[str]
│   └── short_circuited: bool
│
├── errors: Annotated[list[str], operator.add]
│
└── escalations: Annotated[list[Escalation], operator.add]
                                             src/graph/state.py:125-128
    └── Escalation
        ├── agent: str
        ├── reason: str
        └── details: str
```

### Enums

| Enum | Values | File |
|---|---|---|
| **Severity** | `CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFO` | `src/graph/state.py:12-17` |
| **Verdict** | `APPROVE`, `REQUEST_CHANGES`, `ESCALATE` | `src/graph/state.py:20-23` |

### State Field Lifecycle

| Field | Written By | Read By |
|---|---|---|
| `pr_url` | User input | `pr_intake` |
| `repo_path` | User input / `pr_intake` | All analysis agents, `test_executor` |
| `metadata` | `pr_intake` | `route_after_intake`, all analysis agents, `test_planner`, `test_generator`, `review_synthesis` |
| `diff` | `pr_intake` | `docs_types`, `performance`, `architecture`, `test_planner`, `test_generator` |
| `project_config` | `pr_intake` | Available to all agents |
| `agent_findings["style_formatting"]` | `style_formatting` | `test_quality`, `review_synthesis` |
| `agent_findings["docs_types"]` | `docs_types` | `test_quality`, `review_synthesis` |
| `agent_findings["static_analysis"]` | `static_analysis` | `test_quality`, `review_synthesis` |
| `agent_findings["security"]` | `security` | `test_quality`, `review_synthesis` |
| `agent_findings["performance"]` | `performance` | `test_quality`, `review_synthesis` |
| `agent_findings["architecture"]` | `architecture` | `test_quality`, `review_synthesis` |
| `agent_findings["test_quality"]` | `test_quality` | `review_synthesis` |
| `test_plan` | `test_planner` | `test_generator` |
| `generated_test_code` | `test_generator` | `test_executor` |
| `executor_results` | `test_executor` | `route_after_test_gen`, `test_reporter`, `test_quality` |
| `test_diagnostic` | `test_reporter` | `test_quality` |
| `test_assessment` | `test_quality` | `route_after_quality`, `review_synthesis` |
| `test_gen_retries` | `test_generator` (increment) | `route_after_test_gen` |
| `final_report` | `review_synthesis` | Entry point (returned to caller) |
| `errors` | Any agent (via reducer) | `review_synthesis` |
| `escalations` | Any agent (via reducer) | `review_synthesis` |

### Reducer Pattern

Two fields use LangGraph's `Annotated` reducer pattern for safe concurrent writes:

```python
errors: Annotated[list[str], operator.add]           # Appends error strings
escalations: Annotated[list[Escalation], operator.add]  # Appends Escalation objects
```

When multiple agents run in parallel and write to `errors`, LangGraph applies `operator.add` to merge the lists rather than overwriting.

### Dict-Based Parallelism

The `agent_findings` field uses a `dict[str, AgentFindings]` pattern. Each parallel agent writes to a **unique key** (its own agent name), so no reducer is needed — parallel agents never write to the same key. This is a deliberate design choice for lock-free parallel state updates.

---

## 4. Graph Builder (`build_graph`)

### Function Signature

```python
def build_graph(
    settings: Settings,
    obs_manager: ObservabilityManager | None = None,
) -> CompiledStateGraph:
```

**File:** `src/graph/builder.py:28-196`

### LLM Creation

12 LLMs are created via `create_llm(settings, obs_manager, node_name=...)`, one per LLM-using node:

| Variable | `node_name` String | Used By Agent |
|---|---|---|
| `llm_intake` | `"pr_intake"` | PR Intake |
| `llm_style` | `"style_formatting"` | Style & Formatting |
| `llm_docs` | `"docs_types"` | Docs & Types |
| `llm_static` | `"static_analysis"` | Static Analysis |
| `llm_security` | `"security"` | Security |
| `llm_perf` | `"performance"` | Performance |
| `llm_arch` | `"architecture"` | Architecture |
| `llm_test_plan` | `"test_planner"` | Test Planner |
| `llm_test_gen` | `"test_generator"` | Test Generator |
| `llm_test_report` | `"test_reporter"` | Test Reporter |
| `llm_test_quality` | `"test_quality"` | Test Quality |
| `llm_synthesis` | `"review_synthesis"` | Review Synthesis |

**Note:** `test_executor` has NO LLM — it is the only purely tool-based agent.

### Node Factory Pattern

Each agent module exports a `create_*_node(llm, settings)` factory that returns a closure:

```
create_style_formatting_node(llm, settings)
    └── Returns: style_formatting_node(state: ReviewState) -> dict
            └── Captures llm and settings via closure
```

The closure is then wrapped with `trace_node("node_name")`:

```python
style_formatting = trace_node("style_formatting")(
    create_style_formatting_node(llm_style, settings.review)
)
```

**Exception:** `test_executor` factory takes only `settings` (no LLM):

```python
test_executor = trace_node("test_executor")(
    create_test_executor_node(settings.review)
)
```

### `trace_node` Decorator

**File:** `src/observability/tracing.py:13-31`

```
trace_node("node_name")
    │
    ├── logger.info("[node_name] Starting node execution")
    ├── start = time.perf_counter()
    ├── result = func(state)           ◄── Calls the actual node function
    ├── elapsed = perf_counter() - start
    │
    ├── On success:
    │   └── logger.info("[node_name] Completed in {elapsed:.2f}s")
    │
    └── On exception:
        ├── logger.error("[node_name] Failed after {elapsed:.2f}s: {error}")
        └── re-raise exception
```

### Edge Topology

```
                            ┌───────────────────────┐
                            │        START          │
                            └───────────┬───────────┘
                                        │
                                        ▼
                            ┌───────────────────────┐
                            │      pr_intake        │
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
              │                    │     _fan_out_after_intake       │
              │                    │  Returns list of 7 node names   │
              │                    └─────────────────────────────────┘
              │                              │
              │         ┌────────────────────┼────────────────────┐
              │         │                    │                    │
              │    Track A (parallel)        │               Track B
              │         │                    │                    │
              │    ┌────┴────┐               │            ┌──────┴──────┐
              │    │style_   │               │            │test_planner │
              │    │formatting│              │            └──────┬──────┘
              │    └────┬────┘               │                   │
              │    ┌────┴────┐               │                   ▼
              │    │docs_    │               │            ┌──────────────┐
              │    │types    │               │            │test_generator│◄─┐
              │    └────┬────┘               │            └──────┬───────┘  │
              │    ┌────┴────┐               │                   │          │
              │    │static_  │               │                   ▼          │
              │    │analysis │               │       ┌─────────────────┐   │
              │    └────┬────┘               │       │route_after_test │   │
              │    ┌────┴────┐               │       │  gen            │   │
              │    │security │               │       │ syntax_error &  │   │
              │    └────┬────┘               │       │ retries < 2?    │   │
              │    ┌────┴────┐               │       │ ├── yes: retry ─┼───┘
              │    │perf-    │               │       │ └── no: execute │
              │    │ormance  │               │       └────────┬────────┘
              │    └────┬────┘               │                │
              │    ┌────┴────┐               │                ▼
              │    │archi-   │               │         ┌─────────────┐
              │    │tecture  │               │         │test_executor│
              │    └────┬────┘               │         └──────┬──────┘
              │         │                    │                │
              │         │                    │                ▼
              │         │                    │         ┌──────────────┐
              │         │                    │         │test_reporter │
              │         │                    │         └──────┬───────┘
              │         │                    │                │
              │         └────────────────────┼────────────────┘
              │                              │
              │                              ▼
              │                    ┌─────────────────────┐
              │                    │    test_quality      │ ◄── Convergence
              │                    │   (all 7 edges)      │     point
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
                              │   review_synthesis     │
                              └───────────┬───────────┘
                                          │
                                          ▼
                              ┌───────────────────────┐
                              │         END           │
                              └───────────────────────┘
```

### Fan-out Implementation

The graph builder uses a special pattern for parallel fan-out (`src/graph/builder.py:121-155`):

1. Initial simple conditional edges are **overridden** by resetting internal edge storage:
   ```python
   graph._edges = {}
   graph._conditional_edges = {}
   ```

2. A custom `_fan_out_after_intake` function returns a **list** of next node names:
   ```python
   def _fan_out_after_intake(state: ReviewState) -> list[str]:
       result = route_after_intake(state)
       if result == "short_circuit":
           return ["review_synthesis"]
       return [
           "style_formatting", "docs_types", "static_analysis",
           "security", "performance", "architecture", "test_planner",
       ]
   ```

3. `add_conditional_edges` with a list target enables LangGraph's parallel dispatch:
   ```python
   graph.add_conditional_edges("pr_intake", _fan_out_after_intake, [...])
   ```

### Convergence Point

All 7 edges feed into `test_quality`:

```python
graph.add_edge("style_formatting", "test_quality")
graph.add_edge("docs_types", "test_quality")
graph.add_edge("static_analysis", "test_quality")
graph.add_edge("security", "test_quality")
graph.add_edge("performance", "test_quality")
graph.add_edge("architecture", "test_quality")
graph.add_edge("test_reporter", "test_quality")     # End of Track B
```

LangGraph **barrier semantics** ensure `test_quality` only executes after all 7 upstream nodes complete.

---

## 5. DAG Topology & Routing Logic

### All 5 Execution Paths

**Path 1: Short-circuit (Draft PR)**

```
START → pr_intake → route_after_intake
                        │
                        ├── metadata.is_draft == True
                        │
                        ▼
                    review_synthesis → END
                    (empty findings, verdict = APPROVE)
```

**Why:** Draft PRs are work-in-progress. Running full analysis would waste resources and produce irrelevant findings on incomplete code.

**Path 2: Short-circuit (Large PR)**

```
START → pr_intake → route_after_intake
                        │
                        ├── LOC (added + removed) > 400
                        │
                        ▼
                    review_synthesis → END
                    (empty findings, verdict = APPROVE)
```

**Why:** Very large PRs are too broad for meaningful automated review. The system acknowledges this limitation and defers to human review.

**Path 3: Normal Flow (No Retries, Synthesize)**

```
START → pr_intake → fan-out to 7 agents → test_quality → review_synthesis → END
                    ├── 6 analysis agents (parallel)
                    └── test_planner → test_generator → test_executor → test_reporter
```

**Why:** The happy path. All tools run, tests generate and pass, quality is acceptable.

**Path 4: Normal Flow with Test Retry**

```
START → pr_intake → fan-out → ...
                               └── test_generator ──► (syntax error detected)
                                       ▲                      │
                                       │ retries < 2          ▼
                                       └──────────── route_after_test_gen
                                                              │
                                                         retries >= 2
                                                              ▼
                                                       test_executor → ...
```

**Why:** LLM-generated test code may have syntax errors. Retrying with the error message as context allows the LLM to self-correct. Maximum 2 retries prevents infinite loops.

**Path 5: Normal Flow with Escalation**

```
... → test_quality → route_after_quality
                          │
                          ├── quality_score < 0.4
                          ▼
                     review_synthesis → END
                     (verdict = ESCALATE, escalations added)
```

**Why:** When the unified quality assessment is below 40%, the system flags the PR for human escalation rather than making an automated verdict.

### Conditional Routing Functions

| Function | File | Input State Fields | Condition | Returns |
|---|---|---|---|---|
| `route_after_intake` | `src/graph/routing.py:10-22` | `metadata.is_draft`, `metadata.loc_added`, `metadata.loc_removed` | Draft or LOC>400 | `"short_circuit"` or `"continue"` |
| `_fan_out_after_intake` | `src/graph/builder.py:127-140` | (delegates to `route_after_intake`) | Short-circuit vs continue | `["review_synthesis"]` or 7-item list |
| `route_after_test_gen` | `src/graph/routing.py:25-33` | `executor_results.syntax_error`, `test_gen_retries` | Syntax error AND retries<2 | `"retry"` or `"execute"` |
| `route_after_quality` | `src/graph/routing.py:36-44` | `test_assessment.quality_score` | Score < 0.4 | `"escalate"` or `"synthesize"` |

### Decision Trees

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

## 6. Agent Nodes — Part 1: Intake & Analysis

### 6.1 PR Intake Agent

**WHY This Agent Exists:** Every review needs a gateway that extracts metadata, diffs, and file contents from the repository. Without PR Intake, no downstream agent would have the context to analyze. It also determines whether the PR should be short-circuited (draft or too large).

| Attribute | Value |
|---|---|
| **File** | `src/agents/pr_intake.py:35-111` |
| **Factory** | `create_pr_intake_node(llm, settings)` |
| **State READS** | `pr_url`, `repo_path` |
| **State WRITES** | `metadata`, `diff`, `project_config`, `repo_path` |
| **LLM** | Yes (standard invoke, not structured) |
| **Tools Used** | `clone_repo`, `extract_diff`, `get_changed_files`, `get_file_contents`, `get_loc_stats`, `detect_project_config` |
| **Confidence** | N/A (gateway agent) |
| **Error Handling** | `RuntimeError` on diff extraction (graceful fallback), `Exception` on LLM invoke (falls back to title) |

**System Prompt:**

```
You are a PR intake analyst. Given the PR diff and metadata, provide a
concise summary of what this PR does. Focus on:
1. The purpose/intent of the changes
2. Key files modified and why
3. Any potential risk areas

Be concise and factual.
```

**Internal Flow:**

```
pr_intake_node(state)
    │
    ├── 1. Determine repo_path (use state.repo_path or clone from pr_url)
    │      └── clone_repo(pr_url, target_dir=settings.temp_clone_dir)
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
    │
    ├── 7. Build PRMetadata, DiffContext, ProjectConfig
    │
    ├── 8. Optional LLM summary (if py_files and raw_diff exist)
    │      ├── Truncate diff preview to 3000 chars
    │      ├── llm.invoke([system_prompt, human_message])
    │      └── Truncate response to 200 chars
    │      (Exception caught → falls back to metadata.title)
    │
    └── 9. Return state update dict
```

**Example Output (state update):**

```python
{
    "metadata": PRMetadata(
        url="https://github.com/org/repo/pull/42",
        title="Add input validation to API endpoints",
        loc_added=85, loc_removed=12,
        files_changed=["src/api/routes.py", "src/api/validators.py"],
    ),
    "diff": DiffContext(
        raw_diff="diff --git a/src/api/routes.py ...",
        file_contents={"src/api/routes.py": "..."},
    ),
    "project_config": ProjectConfig(has_pyproject=True, has_precommit=True),
    "repo_path": "/tmp/pr_review_abc123",
}
```

---

### 6.2 Style & Formatting Agent

**WHY This Agent Exists:** Consistent code style reduces cognitive load during human review. This agent catches PEP 8 violations, import ordering issues, and formatting inconsistencies that would otherwise clutter human reviewer attention. By automating style checks, human reviewers can focus on logic and design.

| Attribute | Value |
|---|---|
| **File** | `src/agents/style_formatting.py:27-70` |
| **Factory** | `create_style_formatting_node(llm, settings)` |
| **State READS** | `repo_path`, `metadata.files_changed` |
| **State WRITES** | `agent_findings["style_formatting"]` |
| **LLM** | Yes (standard invoke for summary) |
| **Tools Used** | `run_ruff` (rules: E, W, F, I, UP, E711, E712), `check_black` |
| **Confidence** | 0.9 |
| **Error Handling** | LLM exception → fallback summary string |

**System Prompt:**

```
You are a code style reviewer. Given the tool findings from ruff and black,
summarize the style issues found. Group by category and provide actionable
feedback. Be concise.
```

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

| Rule Code | Category | Example |
|---|---|---|
| `E` | PEP 8 errors | Whitespace, indentation |
| `W` | PEP 8 warnings | Deprecated features |
| `F` | Pyflakes | Unused imports, undefined names |
| `I` | isort | Import ordering |
| `UP` | pyupgrade | Python version upgrades |
| `E711` | Comparison | `== None` instead of `is None` |
| `E712` | Comparison | `== True` instead of `is True` |

---

### 6.3 Docs & Types Agent

**WHY This Agent Exists:** Documentation gaps and missing type annotations create maintenance burden. This agent combines three different analysis approaches — ruff docstring rules, mypy strict type checking, and AST-based docstring detection — to provide comprehensive coverage of documentation and type safety issues.

| Attribute | Value |
|---|---|
| **File** | `src/agents/docs_types.py:27-76` |
| **Factory** | `create_docs_types_node(llm, settings)` |
| **State READS** | `repo_path`, `metadata.files_changed` |
| **State WRITES** | `agent_findings["docs_types"]` |
| **LLM** | Yes (standard invoke for summary) |
| **Tools Used** | `run_ruff` (rules: D), `run_mypy` (strict), `check_docstrings` (AST) |
| **Confidence** | 0.85 |
| **Error Handling** | LLM exception → fallback summary string |

**System Prompt:**

```
You are a documentation and type safety reviewer. Given the tool findings,
summarize documentation gaps and type annotation issues. Prioritize public
API surfaces. Be concise.
```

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

### 6.4 Static Analysis Agent

**WHY This Agent Exists:** Beyond surface-level style issues, code can have deeper quality problems: potential bugs, unnecessary complexity, and maintainability risks. This agent uses ruff's bug detection rules and pylint's refactoring checks to catch issues that style-only tools miss.

| Attribute | Value |
|---|---|
| **File** | `src/agents/static_analysis.py:28-70` |
| **Factory** | `create_static_analysis_node(llm, settings)` |
| **State READS** | `repo_path`, `metadata.files_changed` |
| **State WRITES** | `agent_findings["static_analysis"]` |
| **LLM** | Yes (standard invoke for summary) |
| **Tools Used** | `run_ruff` (rules: B, C4, S, SIM), `run_pylint` (checks: W0603, W0612, W0611, R0911, R0912) |
| **Confidence** | 0.9 |
| **Error Handling** | LLM exception → fallback summary string |

**System Prompt:**

```
You are a static analysis expert. Given the tool findings from ruff and pylint,
provide a summary of code quality issues. Focus on bugs, complexity, and
maintainability concerns. Be concise.
```

**Ruff Static Rules:**

| Rule Code | Category | Detects |
|---|---|---|
| `B` | flake8-bugbear | Likely bugs and design problems |
| `C4` | flake8-comprehensions | Unnecessary list/dict/set comprehensions |
| `S` | flake8-bandit | Security issues via ruff |
| `SIM` | flake8-simplify | Code simplification opportunities |

**Pylint Checks:**

| Check Code | Name | Detects |
|---|---|---|
| `W0603` | global-statement | Usage of `global` keyword |
| `W0612` | unused-variable | Variables assigned but never used |
| `W0611` | unused-import | Imported modules never used |
| `R0911` | too-many-return-statements | Functions with excessive returns |
| `R0912` | too-many-branches | Functions with excessive branching |

---

### 6.5 Security Agent

**WHY This Agent Exists:** Security vulnerabilities in code are high-impact and easy to overlook. This agent combines static application security testing (Bandit SAST) with dependency vulnerability scanning (pip-audit) to catch both code-level and supply-chain security issues that could lead to exploits in production.

| Attribute | Value |
|---|---|
| **File** | `src/agents/security.py:25-65` |
| **Factory** | `create_security_node(llm, settings)` |
| **State READS** | `repo_path`, `metadata.files_changed` |
| **State WRITES** | `agent_findings["security"]` |
| **LLM** | Yes (standard invoke for summary) |
| **Tools Used** | `run_bandit` (SAST), `run_pip_audit` (dependency vulns) |
| **Confidence** | 0.85 |
| **Error Handling** | LLM exception → fallback summary string |

**System Prompt:**

```
You are a security reviewer. Given the findings from bandit (SAST) and
pip-audit (dependency vulnerabilities), provide a security assessment.
Classify each finding by risk level and recommend mitigations. Be concise.
```

**Internal Flow:**

```
security_node(state)
    │
    ├── 1. Run Bandit SAST on changed files
    │      └── run_bandit(repo_path, changed_files) → list[Finding]
    │          (severity from issue_severity: HIGH/MEDIUM/LOW)
    │
    ├── 2. Run pip-audit for dependency vulnerabilities
    │      └── run_pip_audit(repo_path) → list[Finding]
    │          (all findings: Severity.HIGH)
    │
    ├── 3. Combine findings
    │
    ├── 4. If findings exist:
    │      ├── Truncate to first 20 for LLM prompt
    │      └── llm.invoke() for assessment summary
    │
    └── 5. Return AgentFindings(confidence=0.85)
```

---

### 6.6 Performance Agent

**WHY This Agent Exists:** Performance anti-patterns are invisible to linters but impactful in production. This agent uses custom AST visitors to detect algorithmic inefficiencies (e.g., `O(n)` membership tests on lists instead of sets) and concurrency hazards (e.g., threading without locks). The LLM then provides optimization suggestions based on actual code context.

| Attribute | Value |
|---|---|
| **File** | `src/agents/performance.py:26-78` |
| **Factory** | `create_performance_node(llm, settings)` |
| **State READS** | `repo_path`, `metadata.files_changed`, `diff.file_contents` |
| **State WRITES** | `agent_findings["performance"]` |
| **LLM** | Yes (standard invoke for summary) |
| **Tools Used** | `check_perf_patterns` (AST), `check_race_conditions` (AST) |
| **Confidence** | 0.75 (lowest among analysis agents) |
| **Error Handling** | LLM exception → fallback summary string |

**System Prompt:**

```
You are a performance reviewer. Given the AST analysis findings about
performance anti-patterns and race conditions, provide actionable
optimization suggestions. Consider algorithmic complexity, memory usage,
and concurrency safety. Be concise.
```

**Internal Flow:**

```
performance_node(state)
    │
    ├── 1. AST analysis on each changed file
    │      ├── check_perf_patterns(full_path) → list[Finding]
    │      └── check_race_conditions(full_path) → list[Finding]
    │
    ├── 2. Extract code snippets for LLM context
    │      └── First 3 changed files × 2000 chars each from diff.file_contents
    │
    ├── 3. If code snippets exist:
    │      ├── Include tool findings count in prompt
    │      └── llm.invoke() with code context
    │
    └── 4. Return AgentFindings(confidence=0.75)
```

**Why confidence = 0.75 (lowest among analysis):** Performance analysis depends heavily on context. AST patterns can produce false positives (e.g., a list membership test on a 3-element list is fine). The lower confidence ensures the synthesis agent weighs performance findings less heavily.

---

### 6.7 Architecture Agent

**WHY This Agent Exists:** Code structure problems compound over time. This agent detects overly long functions, global mutable state, and circular import risks — issues that indicate degrading modularity and design. The LLM assesses overall code organization and separation of concerns based on the diff context.

| Attribute | Value |
|---|---|
| **File** | `src/agents/architecture.py:34-79` |
| **Factory** | `create_architecture_node(llm, settings)` |
| **State READS** | `repo_path`, `metadata.files_changed`, `diff.raw_diff` |
| **State WRITES** | `agent_findings["architecture"]` |
| **LLM** | Yes (standard invoke — **always runs**, not conditional) |
| **Tools Used** | `check_function_length` (max 50 lines), `check_global_mutable_state`, `check_circular_imports` |
| **Confidence** | 0.7 (lowest overall) |
| **Error Handling** | LLM exception → fallback summary string |

**System Prompt:**

```
You are a software architecture reviewer. Given the code structure analysis
(function lengths, global state, imports) and the PR diff, assess:
1. Code organization and modularity
2. Separation of concerns
3. Design pattern adherence
4. Coupling and cohesion

Provide specific, actionable recommendations. Be concise.
```

**Internal Flow:**

```
architecture_node(state)
    │
    ├── 1. AST analysis on each changed file
    │      ├── check_function_length(full_path, max_lines=50)
    │      ├── check_global_mutable_state(full_path)
    │      └── check_circular_imports(full_path)
    │
    ├── 2. Always run LLM (unlike other agents, not conditional on findings)
    │      ├── Include changed files list
    │      ├── Include tool findings count
    │      └── Include diff preview (truncated to 3000 chars)
    │
    └── 3. Return AgentFindings(confidence=0.7)
```

**Why confidence = 0.7 (lowest overall):** Architecture assessment is inherently subjective. The LLM makes judgment calls about design patterns and coupling that may not align with project-specific conventions. The lowest confidence ensures these findings are treated as advisory.

**Why LLM always runs:** Unlike tool-focused agents, architecture review depends primarily on holistic understanding of the codebase, not just tool output. Even with zero tool findings, the LLM may identify design concerns from the diff alone.

---

## 7. Agent Nodes — Part 2: Test Pipeline

### Test Pipeline Flow

```
┌─────────────┐      ┌────────────────┐      ┌───────────────────┐
│ test_planner │─────►│ test_generator │─────►│route_after_test_gen│
└─────────────┘      └────────────────┘      └────────┬──────────┘
                            ▲                          │
                            │                     ┌────┴────┐
                            │                     │         │
                       "retry"                "retry"  "execute"
                       (retries<2)                │         │
                            │                     │         ▼
                            └─────────────────────┘  ┌─────────────┐
                                                     │test_executor│
                                                     └──────┬──────┘
                                                            │
                                                            ▼
                                                     ┌──────────────┐
                                                     │test_reporter │
                                                     └──────┬───────┘
                                                            │
                                                            ▼
                                                     ┌──────────────┐
                                                     │ test_quality │
                                                     └──────────────┘
```

### 7.1 Test Planner Agent

**WHY This Agent Exists:** Before generating test code, the system needs a structured plan. The Test Planner analyzes changed files and creates a prioritized list of test cases targeting core logic, edge cases, and integration points. This structured approach produces more comprehensive test coverage than directly asking an LLM to "write tests."

| Attribute | Value |
|---|---|
| **File** | `src/agents/test_planner.py:33-62` |
| **Factory** | `create_test_planner_node(llm, settings)` |
| **State READS** | `metadata.files_changed`, `diff.file_contents` |
| **State WRITES** | `test_plan` (TestPlan) |
| **LLM** | Yes — **structured output** (`llm.with_structured_output(TestPlan)`) |
| **Tools Used** | None (pure LLM) |
| **Confidence** | N/A |
| **Error Handling** | Exception → empty TestPlan with rationale message |

**System Prompt:**

```
You are a test planning expert. Given the PR diff and changed files, create
a comprehensive test plan.

For each test case, specify:
1. A descriptive name
2. What it tests and why
3. The target function/method
4. Test type: unit, integration, or edge_case

Focus on:
- Core logic paths (happy path + error paths)
- Edge cases and boundary conditions
- Integration points between changed components
- Regression coverage for modified behavior
```

**Internal Flow:**

```
test_planner_node(state)
    │
    ├── 1. Extract code snippets
    │      └── First 5 changed files × 3000 chars each from diff.file_contents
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
        TestCase(name="test_validate_email_valid", description="Happy path",
                 target_function="validate_email", test_type="unit"),
        TestCase(name="test_validate_email_empty", description="Edge case",
                 target_function="validate_email", test_type="edge_case"),
    ],
    rationale="Focus on input validation for the new API endpoint",
    coverage_targets=["src/api/validators.py"],
)
```

---

### 7.2 Test Generator Agent

**WHY This Agent Exists:** Converting a test plan into runnable pytest code requires understanding Python testing conventions, mock patterns, and the source code under test. This agent generates complete, self-contained test files and handles retry logic when the generated code has syntax errors.

| Attribute | Value |
|---|---|
| **File** | `src/agents/test_generator.py:34-90` |
| **Factory** | `create_test_generator_node(llm, settings)` |
| **State READS** | `test_plan`, `metadata.files_changed`, `diff.file_contents`, `test_gen_retries`, `executor_results.output` |
| **State WRITES** | `generated_test_code` |
| **LLM** | Yes (standard invoke, returns raw Python code) |
| **Tools Used** | `write_test_file` (writes generated code to disk) |
| **Confidence** | N/A |
| **Error Handling** | Exception → minimal valid Python code |

**System Prompt:**

```
You are a pytest test code generator. Given a test plan and the source code,
generate complete, runnable pytest test code.

Rules:
1. Use pytest conventions (test_ prefix, fixtures, parametrize where useful)
2. Include necessary imports
3. Use unittest.mock for external dependencies
4. Each test should be independent and self-contained
5. Include docstrings explaining what each test validates
6. Add edge case tests for boundary conditions

Return ONLY valid Python code, no markdown fences or explanations.
```

**Internal Flow:**

```
test_generator_node(state)
    │
    ├── 1. Extract code snippets
    │      └── First 5 changed files × 3000 chars each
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
    └── 7. Return {"generated_test_code": code}
```

**Retry Context Example:**

On the second attempt, the LLM receives additional context:

```
Previous attempt had errors:
FAILED tests/generated/test_generated.py::test_validate - IndentationError:
unexpected indent at line 15
```

This allows the LLM to identify and fix the specific error.

---

### 7.3 Test Executor Agent

**WHY This Agent Exists:** Running generated tests requires subprocess execution of pytest with coverage tracking. This is the only agent that does NOT use an LLM — it is a pure tool executor. Separating execution from generation ensures clean separation of concerns and allows the routing logic to inspect test results independently.

| Attribute | Value |
|---|---|
| **File** | `src/agents/test_executor.py:16-46` |
| **Factory** | `create_test_executor_node(settings)` — **NO LLM parameter** |
| **State READS** | `repo_path` |
| **State WRITES** | `executor_results` (ExecutorResults) |
| **LLM** | **NO** (only agent without LLM) |
| **Tools Used** | `run_pytest(test_path, repo_path, randomly=False, coverage=True)` |
| **Confidence** | N/A |
| **Error Handling** | Exception → ExecutorResults with only `output` field set |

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

### 7.4 Test Reporter Agent

**WHY This Agent Exists:** Raw test output is noisy. The Test Reporter distills pytest results into structured diagnostics: which tests failed and why, what patterns emerge in failures, and what should be improved. This structured analysis feeds into the quality assessment.

| Attribute | Value |
|---|---|
| **File** | `src/agents/test_reporter.py:26-59` |
| **Factory** | `create_test_reporter_node(llm, settings)` |
| **State READS** | `executor_results` |
| **State WRITES** | `test_diagnostic` (TestDiagnosticReport) |
| **LLM** | Yes — **structured output** (`llm.with_structured_output(TestDiagnosticReport)`) |
| **Tools Used** | None (pure LLM analysis of state) |
| **Confidence** | N/A |
| **Error Handling** | Exception → TestDiagnosticReport with only `summary` |

**System Prompt:**

```
You are a test results analyst. Given pytest execution results, provide:
1. A summary of pass/fail rates
2. Analysis of any failures (root cause, pattern)
3. Recommendations for improving test quality

Be specific and actionable.
```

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

### 7.5 Test Quality Agent (Convergence Node)

**WHY This Agent Exists:** This is the **convergence node** where all parallel paths meet. It reads findings from ALL analysis agents plus the test pipeline results, synthesizes a unified quality assessment, and determines the overall quality score that drives the escalation routing decision.

| Attribute | Value |
|---|---|
| **File** | `src/agents/test_quality.py:30-89` |
| **Factory** | `create_test_quality_node(llm, settings)` |
| **State READS** | `agent_findings` (all keys), `executor_results`, `test_diagnostic` |
| **State WRITES** | `test_assessment` (UnifiedTestAssessment), `agent_findings["test_quality"]` |
| **LLM** | Yes — **structured output** (`llm.with_structured_output(UnifiedTestAssessment)`) |
| **Tools Used** | None (pure LLM synthesis of state) |
| **Confidence** | Dynamic — set to `assessment.quality_score` |
| **Error Handling** | Exception → UnifiedTestAssessment(quality_score=0.5, gaps=["Assessment failed"]) |

**System Prompt:**

```
You are a test quality assessor. Given all review findings, test results,
and test diagnostics, provide a unified quality assessment.

Evaluate:
1. Overall code quality score (0.0 to 1.0)
2. Test coverage adequacy
3. Key gaps and risks
4. Final recommendations

Be thorough but concise.
```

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
    │              confidence=assessment.quality_score   ◄── Dynamic!
    │          )
    │
    └── 6. Return {
              "test_assessment": assessment,
              "agent_findings": {..., "test_quality": agent_findings}
          }
```

**Why the Bridge?** The `test_quality` agent writes to BOTH `test_assessment` (for routing) AND `agent_findings["test_quality"]` (for synthesis). This dual-write ensures the synthesis agent can treat it uniformly alongside other agents while the routing function reads the structured assessment.

---

## 8. Agent Node — Part 3: Synthesis

### Review Synthesis Agent

**WHY This Agent Exists:** The final judge. It aggregates findings from all 7+ agents, determines the overall verdict (approve / request_changes / escalate), generates Conventional Comments for each significant finding, and produces the FinalReport that is returned to the caller.

| Attribute | Value |
|---|---|
| **File** | `src/agents/review_synthesis.py:43-141` |
| **Factory** | `create_review_synthesis_node(llm, settings)` |
| **State READS** | `agent_findings` (all keys), `escalations`, `test_assessment` |
| **State WRITES** | `final_report` (FinalReport) |
| **LLM** | Yes (standard invoke for summary text) |
| **Tools Used** | None (pure synthesis) |
| **Confidence** | N/A (final output layer) |
| **Error Handling** | LLM exception → generic summary string |

**System Prompt:**

```
You are a senior code reviewer synthesizing findings from multiple
specialized review agents into a final review.

Your output must include:
1. A verdict: approve, request_changes, or escalate
2. A summary of the review
3. Conventional Comments format for each significant finding:
   - Label: suggestion, issue, nitpick, praise, thought, todo

Rules:
- Critical or High severity findings → request_changes
- If escalations exist → escalate
- Group findings by severity
- Limit to top 20 most important findings
- Be constructive and specific
```

### Verdict Logic Decision Tree

```
state.escalations is not empty?
├── True ─────────────────────────► Verdict.ESCALATE
└── False
    └── Any findings with Severity.CRITICAL or Severity.HIGH?
        ├── True ─────────────────► Verdict.REQUEST_CHANGES
        └── False ────────────────► Verdict.APPROVE
```

### Internal Flow

```
review_synthesis_node(state)
    │
    ├── 1. Collect all findings from agent_findings dict
    │      └── all_findings = flatten all AgentFindings.findings lists
    │
    ├── 2. Group findings by severity
    │      └── findings_by_severity = {
    │              "critical": [...],
    │              "high": [...],
    │              "medium": [...],
    │              "low": [...],
    │              "info": [...]
    │          }
    │
    ├── 3. Determine verdict
    │      ├── If escalations → ESCALATE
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
    │      └── For each: ConventionalComment(
    │              label=label, severity=severity,
    │              file=finding.file, line=finding.line,
    │              body=f"{finding.message}. {finding.suggestion}"
    │          )
    │
    ├── 7. Build agent_summaries dict
    │      └── {agent_name: agent_findings.summary for each agent}
    │
    └── 8. Return {"final_report": FinalReport(
                verdict=..., summary=...,
                findings_by_severity=...,
                conventional_comments=[...],
                total_findings=len(all_findings),
                agent_summaries={...}
           )}
```

### Example FinalReport

```python
FinalReport(
    verdict=Verdict.REQUEST_CHANGES,
    summary="The PR introduces input validation but has 2 high-severity "
            "security issues and 5 medium-severity style violations...",
    findings_by_severity={
        "high": [
            Finding(agent="bandit", severity=HIGH, category="B105",
                    file="src/auth.py", line=42,
                    message="Possible hardcoded password",
                    suggestion="Use environment variables"),
        ],
        "medium": [
            Finding(agent="ruff", severity=MEDIUM, category="E501",
                    file="src/api.py", line=18,
                    message="Line too long (120 > 88)"),
        ],
    },
    conventional_comments=[
        ConventionalComment(
            label="issue", severity=HIGH,
            file="src/auth.py", line=42,
            body="Possible hardcoded password. Use environment variables"),
    ],
    total_findings=7,
    agent_summaries={
        "style_formatting": "Found 5 style issues...",
        "security": "Detected 2 high-severity findings...",
    },
)
```

---

## 9. Tools & Subprocess Runners

### Master Tool Table

| Tool | File | Subprocess Command | Timeout | Output Format | Used By |
|---|---|---|---|---|---|
| `clone_repo` | `src/tools/git_ops.py:13-26` | `git clone --depth 50 --branch {branch} {url} {dir}` | 120s | Path string | `pr_intake` |
| `extract_diff` | `src/tools/git_ops.py:29-40` | `git diff {base}...{head}` | 60s | Unified diff string | `pr_intake` |
| `get_changed_files` | `src/tools/git_ops.py:43-58` | `git diff --name-only {base}...{head}` | 30s | `list[str]` | `pr_intake` |
| `get_file_contents` | `src/tools/git_ops.py:61-71` | (file I/O, no subprocess) | N/A | `dict[str, str]` | `pr_intake` |
| `get_loc_stats` | `src/tools/git_ops.py:74-83` | (string parsing, no subprocess) | N/A | `tuple[int, int]` | `pr_intake` |
| `detect_project_config` | `src/tools/git_ops.py:86-94` | (path checks, no subprocess) | N/A | `dict[str, Any]` | `pr_intake` |
| `run_ruff` | `src/tools/ruff_runner.py:34-77` | `ruff check --output-format json [--select {rules}]` | 60s | JSON → `list[Finding]` | `style_formatting`, `docs_types`, `static_analysis` |
| `check_black` | `src/tools/black_runner.py:10-55` | `black --check --diff` | 60s | Stdout → `list[Finding]` | `style_formatting` |
| `run_mypy` | `src/tools/mypy_runner.py:10-58` | `mypy --strict --no-error-summary --show-column-numbers` | 120s | Stdout → `list[Finding]` | `docs_types` |
| `run_pylint` | `src/tools/pylint_runner.py:21-61` | `pylint --output-format json2 [--enable {checks}]` | 60s | JSON → `list[Finding]` | `static_analysis` |
| `run_bandit` | `src/tools/bandit_runner.py:19-59` | `bandit -f json -r` | 60s | JSON → `list[Finding]` | `security` |
| `run_pip_audit` | `src/tools/pip_audit_runner.py:13-50` | `pip-audit --format json --strict` | 120s | JSON → `list[Finding]` | `security` |
| `run_pytest` | `src/tools/pytest_runner.py:12-76` | `python -m pytest {path} -v --tb=short [--cov]` | 120s | `ExecutorResults` | `test_executor` |
| `write_test_file` | `src/tools/file_ops.py:10-16` | (file I/O, no subprocess) | N/A | Path string | `test_generator` |
| `read_file` | `src/tools/file_ops.py:19-24` | (file I/O, no subprocess) | N/A | String | (utility) |

### Severity Mapping Tables

**Ruff Code → Severity** (`src/tools/ruff_runner.py:12-23`):

| Rule Prefix | Category | Severity |
|---|---|---|
| `E` | PEP 8 errors | MEDIUM |
| `W` | PEP 8 warnings | LOW |
| `F` | Pyflakes | HIGH |
| `I` | isort | LOW |
| `UP` | pyupgrade | LOW |
| `B` | flake8-bugbear | HIGH |
| `C4` | flake8-comprehensions | MEDIUM |
| `S` | flake8-bandit | HIGH |
| `SIM` | flake8-simplify | LOW |
| `D` | pydocstyle | LOW |
| (default) | Unknown codes | INFO |

**Pylint Type → Severity** (`src/tools/pylint_runner.py:12-18`):

| Pylint Type | Severity |
|---|---|
| `convention` | LOW |
| `refactor` | LOW |
| `warning` | MEDIUM |
| `error` | HIGH |
| `fatal` | CRITICAL |
| (default) | INFO |

**Bandit Level → Severity** (`src/tools/bandit_runner.py:12-16`):

| Bandit Level | Severity |
|---|---|
| `HIGH` | HIGH |
| `MEDIUM` | MEDIUM |
| `LOW` | LOW |
| (default) | LOW |

### Tool Detail: Git Operations

**File:** `src/tools/git_ops.py` (94 lines)

| Function | Parameters | Subprocess | Returns |
|---|---|---|---|
| `clone_repo` | `url, target_dir=None, branch="main"` | `git clone --depth 50 --branch {branch}` | Directory path |
| `extract_diff` | `repo_path, base_branch="main", head_branch="HEAD"` | `git diff {base}...{head}` | Diff string |
| `get_changed_files` | `repo_path, base_branch="main", head_branch="HEAD"` | `git diff --name-only` | File list |
| `get_file_contents` | `repo_path, files` | (reads files) | `dict[path, content]` |
| `get_loc_stats` | `diff_text` | (parses +/- lines) | `(added, removed)` |
| `detect_project_config` | `repo_path` | (checks file existence) | Config dict |

`detect_project_config` checks for: `pyproject.toml`, `.pre-commit-config.yaml`, `ruff.toml`, `.ruff.toml`, `mypy.ini`, `.mypy.ini`.

### Tool Detail: Ruff Runner

**File:** `src/tools/ruff_runner.py` (77 lines)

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

### Tool Detail: Pytest Runner

**File:** `src/tools/pytest_runner.py` (76 lines)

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

### Timeout Summary

| Tool | Default Timeout |
|---|---|
| `clone_repo` | 120s |
| `extract_diff` | 60s |
| `get_changed_files` | 30s |
| `run_ruff` | 60s |
| `check_black` | 60s |
| `run_mypy` | 120s |
| `run_pylint` | 60s |
| `run_bandit` | 60s |
| `run_pip_audit` | 120s |
| `run_pytest` | 120s |

---

## 10. AST Visitors Deep Dive

**File:** `src/tools/ast_visitors.py` (209 lines)

### Visitor Functions Table

| Function | AST Nodes Inspected | Pattern Detected | Severity | Used By |
|---|---|---|---|---|
| `check_function_length` | `FunctionDef`, `AsyncFunctionDef` | Functions > 50 lines | MEDIUM | `architecture` |
| `check_docstrings` | `FunctionDef`, `AsyncFunctionDef` | Missing public docstrings | LOW | `docs_types` |
| `check_global_mutable_state` | `Assign` (module-level) | `list`, `dict`, `set` at module scope | MEDIUM | `architecture` |
| `check_perf_patterns` | `Compare`, `For` | List-in-membership, string concat in loop | MEDIUM / LOW | `performance` |
| `check_race_conditions` | (source text scan) | `import threading` without `Lock()/RLock()` | HIGH | `performance` |
| `check_circular_imports` | `Import`, `ImportFrom` | Imports inside function bodies | LOW | `architecture` |

### Helper: `_parse_file`

```python
def _parse_file(file_path: str) -> ast.AST | None:
    source = Path(file_path).read_text(encoding="utf-8")
    return ast.parse(source, filename=file_path)
    # Catches SyntaxError, FileNotFoundError → returns None
```

All visitor functions call `_parse_file` first and return an empty list if parsing fails.

### Visitor Details

#### `check_function_length(file_path, max_lines=50)`

Walks the AST for `FunctionDef` and `AsyncFunctionDef` nodes. Calculates function body length as `end_lineno - lineno`. If longer than `max_lines` (default 50), creates a finding.

**Example trigger:**
```python
def overly_long_handler():    # line 10
    # ... 60+ lines of code
    pass                       # line 72
```

**Resulting Finding:**
```python
Finding(agent="ast_visitor", severity=MEDIUM, category="function-length",
        file="handler.py", line=10,
        message="Function 'overly_long_handler' is 62 lines (max 50)",
        suggestion="Consider breaking into smaller functions")
```

#### `check_docstrings(file_path)`

Walks `FunctionDef` and `AsyncFunctionDef` nodes. Skips private functions (name starts with `_`). Checks if first body element is `ast.Expr` containing `ast.Constant` (a docstring).

**Example trigger:**
```python
def public_api_function(x):    # No docstring!
    return x + 1
```

#### `check_global_mutable_state(file_path)`

Finds module-level `ast.Assign` nodes where the value is `ast.List`, `ast.Dict`, or `ast.Set`. Skips variables starting with `_`.

**Example trigger:**
```python
CACHE = {}          # Mutable dict at module level → MEDIUM finding
_internal = []      # Skipped (private)
MAX_SIZE = 100      # Skipped (not mutable type)
```

#### `check_perf_patterns(file_path)`

**Pattern 1: List comprehension in membership test**
Walks `ast.Compare` nodes looking for `In` or `NotIn` operators where the comparator is a `ast.ListComp`. Severity: MEDIUM.

**Example trigger:**
```python
if x in [item.name for item in items]:    # O(n) on every check
    pass
```

**Pattern 2: String concatenation in loop**
Walks `ast.For` nodes looking for `ast.AugAssign` with `ast.Add` op on a string target. Severity: LOW.

**Example trigger:**
```python
result = ""
for item in items:
    result += str(item)    # O(n^2) string building
```

#### `check_race_conditions(file_path)`

Reads the raw source text (not AST). Checks if `"import threading"` appears without `"Lock()"` or `"RLock()"`. Severity: HIGH.

**Example trigger:**
```python
import threading

def worker():
    global counter
    counter += 1    # Race condition: no lock protection!
```

#### `check_circular_imports(file_path)`

Walks `ast.Import` and `ast.ImportFrom` nodes that appear inside `FunctionDef` or `AsyncFunctionDef` bodies (detected by AST parent traversal). In-function imports are a common workaround for circular dependencies. Severity: LOW.

**Example trigger:**
```python
def process():
    from myapp.models import User    # Import inside function → LOW finding
    return User.objects.all()
```

---

## 11. Observability System

### ObservabilityManager

**File:** `src/observability/__init__.py:22-29`

```
ObservabilityManager (dataclass)
├── callbacks: list[BaseCallbackHandler]    Langfuse callback handlers
├── llm_kwargs: dict[str, Any]              Helicone/Braintrust proxy kwargs
├── active_providers: list[str]             ["langsmith", "langfuse", ...]
└── _langfuse_settings: Any                 Cached for session callback creation
```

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

| Provider | Mechanism | Setup Location | Conflict Handling |
|---|---|---|---|
| **LangSmith** | Environment variables (automatic) | `providers.py:19-22` | No conflict — works alongside others |
| **Langfuse** | LangChain callback handler | `providers.py:25-46` | No conflict — callback-based |
| **Helicone** | OpenAI proxy (base_url override) | `providers.py:52-58` | Takes precedence over Braintrust |
| **Braintrust** | OpenAI proxy (base_url override) | `providers.py:61-67` | Skipped if Helicone enabled |

### `create_llm` Function

**File:** `src/observability/__init__.py:71-91`

```python
create_llm(settings, manager, node_name="") → ChatOpenAI
    │
    ├── Base kwargs from settings.llm:
    │   ├── model: "gpt-4o"
    │   ├── temperature: 0.0
    │   ├── max_tokens: 4096
    │   ├── api_key: "sk-proj-..."
    │   └── request_timeout: 60
    │
    ├── Merge manager.llm_kwargs (proxy base_url + headers)
    │
    ├── If Helicone enabled and node_name provided:
    │   └── default_headers["Helicone-Session-Name"] = node_name
    │       (Enables per-agent session tracking in Helicone dashboard)
    │
    └── Return ChatOpenAI(**kwargs)
```

### Callback Lifecycle

```
Phase 1: Creation
    configure_observability() → ObservabilityManager(callbacks=[langfuse_handler])

Phase 2: Injection
    graph.invoke(state, config={"callbacks": get_callbacks(manager)})
    └── Shallow copy of manager.callbacks → LangGraph config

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
    └── For each callback with langfuse.flush():
        └── langfuse.flush()  # Send buffered events to server
```

### CompositeCallbackManager

**File:** `src/observability/callbacks.py:10-33`

```python
class CompositeCallbackManager:
    """Aggregates multiple callback handlers for LangGraph config propagation."""

    def __init__(self, handlers=None)
    def add_handler(self, handler)
    def handlers -> list[BaseCallbackHandler]

    def with_metadata(self, node_name, run_id="") -> dict:
        # Returns {"callbacks": [...], "metadata": {"node_name": ..., "run_id": ...}}

    def get_config(self) -> dict:
        # Returns {"callbacks": [...]}
```

### Session Callbacks

**File:** `src/observability/__init__.py:98-120`

```python
create_session_callbacks(manager, session_id, user_id=None)
    │
    ├── If Langfuse not enabled → return base callbacks
    │
    └── For each existing callback with langfuse attribute:
        └── Create new LangfuseCallbackHandler with session_id + user_id
            (Enables per-session grouping in Langfuse dashboard)
```

---

## 12. Streamlit UI

**File:** `src/streamlit_app/app.py` (142 lines)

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
│ - Tests(4) │  │ Verdict: :green[APPROVE]                         │  │
│ - Quality  │  ├──────┬──────┬──────┬──────┐                      │  │
│ - Synthesis│  │ Total│Agents│Crit. │ High │                      │  │
│            │  │  12  │  8   │  0   │  2   │                      │  │
│            │  ├──────┴──────┴──────┴──────┘                      │  │
│            │  │ Summary: The PR introduces...                     │  │
│            │  │                                                    │  │
│            │  │ ▸ CRITICAL (0)                                    │  │
│            │  │ ▾ HIGH (2)       ◄── auto-expanded               │  │
│            │  │   [bandit] auth.py:42 — Hardcoded password       │  │
│            │  │ ▸ MEDIUM (5)                                      │  │
│            │  │ ▸ LOW (3)                                         │  │
│            │  │                                                    │  │
│            │  │ Conventional Comments: ...                        │  │
│            │  │ ▸ Agent Summaries                                 │  │
│            │  └──────────────────────────────────────────────────┘  │
└────────────┴─────────────────────────────────────────────────────────┘
```

### Page Configuration

```python
st.set_page_config(
    page_title="Multi-Agent PR Review",
    page_icon="🔍",
    layout="wide",
)
```

### User Input Flow

1. User enters a local repository path OR a GitHub PR URL (or both)
2. Clicks "Start Review" button
3. Spinner displays: "Running multi-agent review..."
4. System initializes: `get_settings()` → `configure_observability()` → `build_graph()`
5. Graph invoked: `graph.invoke(initial_state, config={callbacks})`
6. Results displayed via `_display_results(result)`

### Result Display Logic

**Verdict Color Mapping:**

| Verdict | Color |
|---|---|
| `APPROVE` | green |
| `REQUEST_CHANGES` | orange |
| `ESCALATE` | red |

**Severity Auto-Expand:** `critical` and `high` severity sections are auto-expanded; others are collapsed by default.

**Display Sections:**
1. Verdict banner with color
2. 4-column metrics: Total Findings, Agents Run, Critical count, High count
3. Summary text
4. Findings by severity (expandable per severity)
5. Conventional Comments list
6. Agent Summaries (expandable)

---

## 13. Evaluation Framework

### Directory Structure

```
evals/
├── eval_finding_accuracy.py        Evaluates individual finding detection
├── eval_review_quality.py          Evaluates overall review quality
├── datasets/
│   ├── finding_accuracy.json       3 test cases for finding detection
│   └── review_quality.json         2 test cases for review quality
└── scorers/
    ├── finding_scorers.py          finding_category_match, severity_accuracy
    └── review_scorers.py           verdict_accuracy, findings_count_accuracy
```

### Scorer Functions

| Scorer | File | Input | Output | Logic |
|---|---|---|---|---|
| `finding_category_match` | `scorers/finding_scorers.py:8-20` | `output_findings, expected_findings` | `0.0-1.0` | Intersection of category sets / expected count |
| `severity_accuracy` | `scorers/finding_scorers.py:23-41` | `output_findings, expected_findings` | `0.0-1.0` | For each expected, check if output has matching category+severity |
| `verdict_accuracy` | `scorers/review_scorers.py:8-12` | `output, expected` | `0.0` or `1.0` | Binary: verdict matches or not |
| `findings_count_accuracy` | `scorers/review_scorers.py:15-22` | `output, expected` | `0.0` or `1.0` | 1.0 if count in [min_findings, max_findings] range |

### Dataset Samples

**`finding_accuracy.json`** (3 samples):

```json
[
    {"code": "password = 'secret123'",
     "expected_findings": [{"category": "hardcoded-password", "severity": "high"}]},
    {"code": "def very_long_function():\n    pass",
     "expected_findings": []},
    {"code": "eval(user_input)",
     "expected_findings": [{"category": "eval-usage", "severity": "high"}]}
]
```

**`review_quality.json`** (2 samples):

```json
[
    {"input": {"repo_path": "/tmp/sample_repo", "files": ["main.py"],
               "diff": "+def foo():\n+    x = 1\n+    return x"},
     "expected": {"verdict": "approve", "min_findings": 0, "max_findings": 5}},
    {"input": {"repo_path": "/tmp/sample_repo", "files": ["auth.py"],
               "diff": "+import os\n+password = 'hardcoded123'\n+eval(user_input)"},
     "expected": {"verdict": "request_changes", "min_findings": 2, "max_findings": 20}}
]
```

### Status

The evaluation framework is **scaffolded but not wired up**. The `run_eval()` functions load datasets and reference scorers but do not yet invoke the actual graph or tools. To activate:

1. Import and call `graph.invoke()` or individual tool functions per sample
2. Map outputs to the expected format for scorers
3. Aggregate scores across all samples

---

## 14. Complete File Map

```
11-multi-agent-pr-review/                           (3,706 lines Python)
│
├── conf/                                            YAML configuration
│   ├── config.yaml                                  8 lines
│   ├── llm/
│   │   ├── openai.yaml                              5 lines
│   │   └── azure_openai.yaml                        7 lines
│   └── review/
│       ├── default.yaml                             22 lines
│       └── strict.yaml                              22 lines
│
├── docs/
│   └── SYSTEM_ARCHITECTURE.md                       This file
│
├── evals/                                           Evaluation framework
│   ├── eval_finding_accuracy.py                     22 lines
│   ├── eval_review_quality.py                       22 lines
│   ├── datasets/
│   │   ├── finding_accuracy.json                    18 lines
│   │   └── review_quality.json                      26 lines
│   └── scorers/
│       ├── finding_scorers.py                       41 lines
│       └── review_scorers.py                        22 lines
│
├── examples/                                        Entry points
│   ├── review_local_pr.py                           55 lines
│   └── review_github_pr.py                          49 lines
│
├── src/                                             Main source code
│   ├── __init__.py                                  1 line
│   │
│   ├── agents/                                      13 agents
│   │   ├── __init__.py                              31 lines
│   │   ├── pr_intake.py                             113 lines
│   │   ├── style_formatting.py                      70 lines
│   │   ├── docs_types.py                            76 lines
│   │   ├── static_analysis.py                       70 lines
│   │   ├── security.py                              65 lines
│   │   ├── performance.py                           78 lines
│   │   ├── architecture.py                          79 lines
│   │   ├── test_planner.py                          62 lines
│   │   ├── test_generator.py                        90 lines
│   │   ├── test_executor.py                         46 lines
│   │   ├── test_reporter.py                         59 lines
│   │   ├── test_quality.py                          89 lines
│   │   └── review_synthesis.py                      141 lines
│   │
│   ├── config/                                      Configuration
│   │   ├── __init__.py                              5 lines
│   │   └── settings.py                              80 lines
│   │
│   ├── graph/                                       LangGraph orchestration
│   │   ├── __init__.py                              6 lines
│   │   ├── state.py                                 170 lines
│   │   ├── builder.py                               196 lines
│   │   └── routing.py                               44 lines
│   │
│   ├── observability/                               Observability layer
│   │   ├── __init__.py                              153 lines
│   │   ├── tracing.py                               31 lines
│   │   ├── providers.py                             67 lines
│   │   └── callbacks.py                             33 lines
│   │
│   ├── streamlit_app/                               Web UI
│   │   ├── __init__.py                              0 lines
│   │   └── app.py                                   142 lines
│   │
│   └── tools/                                       10 tool modules
│       ├── __init__.py                              1 line
│       ├── git_ops.py                               94 lines
│       ├── ruff_runner.py                           77 lines
│       ├── black_runner.py                          55 lines
│       ├── mypy_runner.py                           58 lines
│       ├── pylint_runner.py                         61 lines
│       ├── bandit_runner.py                         59 lines
│       ├── pip_audit_runner.py                      50 lines
│       ├── pytest_runner.py                         76 lines
│       ├── ast_visitors.py                          209 lines
│       └── file_ops.py                              24 lines
│
├── tests/                                           Test suite (57 tests)
│   ├── __init__.py                                  0 lines
│   ├── conftest.py                                  145 lines
│   ├── unit/
│   │   ├── __init__.py                              0 lines
│   │   ├── test_state.py                            133 lines
│   │   ├── test_routing.py                          82 lines
│   │   ├── test_settings.py                         36 lines
│   │   ├── test_agents_style.py                     36 lines
│   │   ├── test_agents_security.py                  35 lines
│   │   ├── test_agents_synthesis.py                 57 lines
│   │   ├── test_tools_ast.py                        80 lines
│   │   ├── test_tools_git_ops.py                    49 lines
│   │   └── test_tools_ruff.py                       56 lines
│   └── integration/
│       ├── __init__.py                              0 lines
│       └── test_graph_e2e.py                        25 lines
│
├── pyproject.toml                                   66 lines
├── poetry.lock                                      (locked dependencies)
├── README.md                                        Documentation
├── .env.example                                     Template
└── .gitignore                                       Standard
```

**Total Python:** 3,706 lines across 60 files.

---

## 15. Dependency & Prerequisites Chain

### Initialization Order

```
Level 0: External Dependencies
    └── Python 3.10+, git, ruff, black, mypy, pylint, bandit, pip-audit, pytest

Level 1: Configuration
    └── Settings ◄── .env file + YAML configs
        ├── ReviewSettings (max_loc, max_retries, confidence_threshold)
        ├── LLMSettings (api_key, model, temperature)
        └── *ObservabilitySettings (4 providers)

Level 2: Observability
    └── ObservabilityManager ◄── Settings
        ├── callbacks: [LangfuseCallbackHandler]
        └── llm_kwargs: {base_url, default_headers}

Level 3: LLM Instances
    └── create_llm() × 12 ◄── Settings + ObservabilityManager
        └── ChatOpenAI(model, temperature, max_tokens, api_key, **proxy_kwargs)

Level 4: Graph Construction
    └── build_graph() ◄── Settings + ObservabilityManager
        ├── 13 node closures (each captures LLM + settings)
        ├── Edge topology (fan-out, convergence, conditionals)
        └── graph.compile() → CompiledStateGraph

Level 5: Execution
    └── graph.invoke(state, config) ◄── CompiledStateGraph
        └── Runs all nodes per DAG topology
        └── Returns final state with FinalReport

Level 6: Cleanup
    └── flush_callbacks(manager)
        └── Sends buffered Langfuse events to server
```

### Component Dependency Graph

```
┌──────────────┐
│   settings   │ ◄── .env, conf/*.yaml
└──────┬───────┘
       │
       ├─────────────────────────────┐
       ▼                             ▼
┌──────────────┐          ┌──────────────────┐
│ observability │          │   graph/state    │
│  __init__    │          │  (Pydantic models)│
│  providers   │          └──────────────────┘
│  tracing     │                    ▲
│  callbacks   │                    │
└──────┬───────┘          ┌────────┴─────────┐
       │                  │   graph/routing   │
       │                  └──────────────────┘
       │                           ▲
       ├───────────────────────────┤
       ▼                           │
┌──────────────┐          ┌────────┴─────────┐
│  create_llm  │─────────►│  graph/builder   │
│   × 12       │          │  (build_graph)   │
└──────────────┘          └────────┬─────────┘
                                   │
                          ┌────────┴─────────┐
                          │ 13 agent modules │
                          │  (src/agents/*)  │
                          └────────┬─────────┘
                                   │
                          ┌────────┴─────────┐
                          │  10 tool modules │
                          │  (src/tools/*)   │
                          └──────────────────┘
```

### External Tool Dependencies

| Tool | Binary | Required For | Install |
|---|---|---|---|
| `git` | `git` | `clone_repo`, `extract_diff`, `get_changed_files` | System package |
| `ruff` | `ruff` | `run_ruff` (style, docs, static analysis) | `pip install ruff` |
| `black` | `black` | `check_black` (formatting) | `pip install black` |
| `mypy` | `mypy` | `run_mypy` (type checking) | `pip install mypy` |
| `pylint` | `pylint` | `run_pylint` (code quality) | `pip install pylint` |
| `bandit` | `bandit` | `run_bandit` (security SAST) | `pip install bandit[toml]` |
| `pip-audit` | `pip-audit` | `run_pip_audit` (dependency vulns) | `pip install pip-audit` |
| `pytest` | `python -m pytest` | `run_pytest` (test execution) | `pip install pytest` |

All are included in `pyproject.toml` dependencies and installed via `poetry install`.

---

## 16. End-to-End Runtime Data Flow

### Sample Scenario

**Input:** Local repository at `/tmp/my-pr`, containing 3 changed Python files, 180 LOC total.

---

**Step 1: User Input**

```python
initial_state = ReviewState(repo_path="/tmp/my-pr")
result = graph.invoke(initial_state, config={"callbacks": [...]})
```

State: `{pr_url: "", repo_path: "/tmp/my-pr", ...all defaults...}`

---

**Step 2: PR Intake**

```
Agent: pr_intake
Reads:  state.repo_path = "/tmp/my-pr"

Tools called:
├── extract_diff("/tmp/my-pr")         → raw_diff (unified diff, 450 lines)
├── get_changed_files("/tmp/my-pr")    → ["src/api.py", "src/auth.py", "src/utils.py"]
├── get_file_contents(repo_path, [...])→ {file: contents} for 3 files
├── get_loc_stats(raw_diff)            → (120, 60)  # 120 added, 60 removed
└── detect_project_config("/tmp/my-pr")→ {has_pyproject: True, has_precommit: False}

LLM call: Summarize diff (truncated to 3000 chars) → "Adds input validation..."

State writes:
├── metadata = PRMetadata(loc_added=120, loc_removed=60,
│                files_changed=["src/api.py","src/auth.py","src/utils.py"],
│                is_draft=False)
├── diff = DiffContext(raw_diff="...", file_contents={...})
├── project_config = ProjectConfig(has_pyproject=True)
└── repo_path = "/tmp/my-pr"
```

---

**Step 3: Routing — `route_after_intake`**

```
Check: metadata.is_draft = False        → continue
Check: loc_added + loc_removed = 180    → 180 ≤ 400 → continue
Result: "continue" → fan-out to 7 nodes
```

---

**Step 4: Fan-out (Parallel Execution)**

All 7 nodes run concurrently:

**Track A — 6 Analysis Agents (parallel):**

```
style_formatting:
├── run_ruff(rules=[E,W,F,I,UP,E711,E712]) → 5 findings
├── check_black() → 1 finding (api.py needs reformatting)
├── LLM summary: "6 style issues: 3 import ordering, 2 whitespace, 1 formatting"
└── Writes: agent_findings["style_formatting"] = AgentFindings(confidence=0.9, ...)

docs_types:
├── run_ruff(rules=[D]) → 3 findings (missing docstrings)
├── run_mypy(strict) → 4 findings (missing type annotations)
├── check_docstrings(AST) → 2 findings (public functions without docs)
├── LLM summary: "9 docs/type issues on public API surfaces"
└── Writes: agent_findings["docs_types"] = AgentFindings(confidence=0.85, ...)

static_analysis:
├── run_ruff(rules=[B,C4,S,SIM]) → 2 findings
├── run_pylint(enable=[W0603,...]) → 1 finding (unused variable)
├── LLM summary: "3 issues: 1 potential bug, 1 unused var, 1 simplification"
└── Writes: agent_findings["static_analysis"] = AgentFindings(confidence=0.9, ...)

security:
├── run_bandit(changed_files) → 1 finding (hardcoded password, HIGH)
├── run_pip_audit() → 0 findings
├── LLM summary: "1 high-severity: hardcoded password in auth.py:42"
└── Writes: agent_findings["security"] = AgentFindings(confidence=0.85, ...)

performance:
├── check_perf_patterns(each file) → 1 finding (list comprehension in membership)
├── check_race_conditions(each file) → 0 findings
├── LLM summary (with code context): "1 perf issue in utils.py"
└── Writes: agent_findings["performance"] = AgentFindings(confidence=0.75, ...)

architecture:
├── check_function_length(each file) → 1 finding (65-line function)
├── check_global_mutable_state() → 0 findings
├── check_circular_imports() → 0 findings
├── LLM summary (always runs): "1 long function; overall structure acceptable"
└── Writes: agent_findings["architecture"] = AgentFindings(confidence=0.7, ...)
```

**Track B — Test Pipeline (sequential):**

```
test_planner:
├── Extract code from 3 files × 3000 chars
├── LLM structured output → TestPlan with 6 test cases
└── Writes: test_plan = TestPlan(test_cases=[...6 cases...])
```

---

**Step 5: Test Generator**

```
Agent: test_generator
Reads:  test_plan (6 cases), diff.file_contents, test_gen_retries=0

├── Build plan text from 6 test cases
├── LLM invoke → Python pytest code (45 lines)
├── Strip markdown fences
├── write_test_file("tests/generated/test_generated.py", code)
└── Writes: generated_test_code = "import pytest\n..."
```

---

**Step 6: Routing — `route_after_test_gen`**

```
Check: executor_results.syntax_error = False  (default, no previous run)
Result: "execute"
```

---

**Step 7: Test Executor**

```
Agent: test_executor (NO LLM)
Reads:  repo_path

├── run_pytest("tests/generated/test_generated.py",
│              repo_path="/tmp/my-pr", randomly=False, coverage=True)
├── Parse output: 5 passed, 1 failed, 0 errors
├── Parse coverage: 72.3%
└── Writes: executor_results = ExecutorResults(
        passed=5, failed=1, total=6, coverage_pct=72.3,
        syntax_error=False
    )
```

---

**Step 8: Test Reporter**

```
Agent: test_reporter
Reads:  executor_results

├── Format: "Passed: 5, Failed: 1, Coverage: 72.3%"
├── LLM structured output → TestDiagnosticReport
└── Writes: test_diagnostic = TestDiagnosticReport(
        summary="5/6 tests passing. 1 failure in test_validate_empty...",
        failure_analysis=["test_validate_empty: assertion error on line 28"],
        recommendations=["Add null check before validation"]
    )
```

---

**Step 9: Test Quality (Convergence)**

```
Agent: test_quality
Reads:  agent_findings (6 keys), executor_results, test_diagnostic

├── Aggregate: 22 total findings across 6 agents
├── Format all agent summaries
├── LLM structured output → UnifiedTestAssessment
└── Writes:
    ├── test_assessment = UnifiedTestAssessment(
    │       quality_score=0.68,    ◄── Above 0.4 threshold
    │       gaps=["Missing edge case coverage for auth module"],
    │       recommendations=["Add security-focused tests"]
    │   )
    └── agent_findings["test_quality"] = AgentFindings(
            confidence=0.68    ◄── Set to quality_score
        )
```

---

**Step 10: Routing — `route_after_quality`**

```
Check: test_assessment.quality_score = 0.68 ≥ 0.4
Result: "synthesize"
```

---

**Step 11: Review Synthesis**

```
Agent: review_synthesis
Reads:  agent_findings (7 keys), escalations=[], test_assessment

├── Collect all findings: 22 findings from all agents
├── Group by severity:
│   ├── high: 1 (bandit hardcoded password)
│   ├── medium: 8 (ruff E, mypy, function length, perf pattern)
│   ├── low: 11 (ruff W/I, docstrings, circular import risk)
│   └── info: 2
│
├── Determine verdict:
│   ├── escalations empty → not ESCALATE
│   ├── high findings exist (1) → REQUEST_CHANGES
│
├── LLM invoke for summary text
│
├── Generate Conventional Comments (top 20, sorted by severity):
│   ├── ConventionalComment(label="issue", severity=HIGH,
│   │       file="src/auth.py", line=42,
│   │       body="Possible hardcoded password. Use env variables")
│   ├── ConventionalComment(label="suggestion", severity=MEDIUM, ...)
│   └── ... (20 total)
│
└── Writes: final_report = FinalReport(
        verdict=REQUEST_CHANGES,
        summary="PR adds input validation but has 1 high-severity...",
        findings_by_severity={...},
        conventional_comments=[...20 comments...],
        total_findings=22,
        agent_summaries={
            "style_formatting": "6 style issues...",
            "security": "1 high-severity...",
            ...
        }
    )
```

---

**Step 12: END**

```
Graph returns final state.
Entry point extracts result["final_report"].

CLI output:
============================================================
REVIEW VERDICT: REQUEST_CHANGES
Total findings: 22
============================================================

Summary:
PR adds input validation but has 1 high-severity security issue...

────────────────────────────────────────────────────────────
Conventional Comments:
  issue (high): src/auth.py:42 — Possible hardcoded password. Use env variables
  suggestion (medium): src/utils.py:15 — List comprehension in membership test...
  ...
```

---

## Technology Stack

| Component | Technology | Version |
|---|---|---|
| Orchestration | LangGraph | ^0.4.0 |
| LLM Framework | LangChain | ^0.3.0 |
| LLM Provider | OpenAI (GPT-4o) | via langchain-openai ^0.3.0 |
| State Management | Pydantic v2 | ^2.6.0 |
| Configuration | Pydantic Settings | ^2.2.0 |
| Linting | Ruff | >=0.4.0 |
| Formatting | Black | ^24.1.0 |
| Type Checking | Mypy | ^1.8.0 |
| Code Quality | Pylint | ^3.0.0 |
| Security (SAST) | Bandit | ^1.7.0 |
| Dependency Audit | pip-audit | ^2.7.0 |
| Testing | pytest | ^8.0.0 |
| Git | GitPython | ^3.1.40 |
| Web UI | Streamlit | ^1.32.0 |
| Logging | Loguru | ^0.7.2 |
| Observability | LangSmith, Langfuse, Helicone, Braintrust | Various |
