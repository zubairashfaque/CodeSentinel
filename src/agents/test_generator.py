"""Test Generator agent: generates pytest test code from the test plan."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config.settings import ReviewSettings
from src.graph.state import ReviewState
from src.tools.file_ops import write_test_file

TEST_GEN_SYSTEM_PROMPT = (
    """You are a pytest test code generator. Given a test """
    """plan and the source code, generate complete, runnable """
    """pytest test code.

Rules:
1. Use pytest conventions (test_ prefix, fixtures, parametrize where useful)
2. Include necessary imports
3. Use unittest.mock for external dependencies
4. Each test should be independent and self-contained
5. Include docstrings explaining what each test validates
6. Add edge case tests for boundary conditions

Return ONLY valid Python code, no markdown fences or explanations."""
)


def create_test_generator_node(llm: ChatOpenAI, settings: ReviewSettings):
    """Create a test generator node."""

    def test_generator_node(
        state: ReviewState, config: RunnableConfig | None = None
    ) -> dict[str, Any]:
        """Generate test code from the test plan."""
        plan = state.test_plan
        code_snippets = ""
        for f in state.metadata.files_changed[:5]:
            content = state.diff.file_contents.get(f, "")
            if content:
                code_snippets += f"\n--- {f} ---\n{content[:3000]}\n"

        plan_text = "\n".join(
            f"- {tc.name}: {tc.description} (target: {tc.target_function}, type: {tc.test_type})"
            for tc in plan.test_cases
        )

        retry_context = ""
        if state.test_gen_retries > 0:
            retry_context = (
                f"\n\nPrevious attempt had errors. Fix these issues:\n"
                f"{state.executor_results.output[:2000]}"
            )

        messages = [
            SystemMessage(content=TEST_GEN_SYSTEM_PROMPT),
            HumanMessage(
                content=f"Test Plan:\n{plan_text}\n\nSource Code:\n{code_snippets}{retry_context}"
            ),
        ]

        try:
            response = llm.invoke(messages, config=config)
            test_code = response.content or ""
            # Strip markdown fences if present
            if test_code.startswith("```"):
                lines = test_code.split("\n")
                if lines[-1].strip() == "```":
                    test_code = "\n".join(lines[1:-1])
                else:
                    test_code = "\n".join(lines[1:])
        except Exception as e:
            logger.warning("Test generator LLM failed: {}", e)
            test_code = f"# Test generation failed: {e}\nimport pytest\n"

        # Write test file
        test_dir = Path(state.repo_path) / "tests" / "generated"
        test_dir.mkdir(parents=True, exist_ok=True)
        test_path = str(test_dir / "test_generated.py")
        write_test_file(test_path, test_code)

        logger.info("Test Generator: wrote {} chars of test code", len(test_code))
        return {"generated_test_code": test_code}

    return test_generator_node
