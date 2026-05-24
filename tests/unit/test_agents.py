# tests/unit/test_agents.py
import logging
from typing import Any, Dict, List
from unittest.mock import MagicMock

import pytest

# Core framework types now import correctly because shadowing is gone
from genie_tooling.agents.base_agent import BaseAgent
from genie_tooling.agents.types import (
    PlanModelPydantic,
    PlannedStep,
)
# Agent implementations now import correctly
from genie_tooling.agents.plan_and_execute_agent import (
    DEFAULT_PLANNER_SYSTEM_PROMPT_ID,
    PlanAndExecuteAgent,
)
from genie_tooling.agents.react_agent import (
    DEFAULT_REACT_MAX_ITERATIONS,
    DEFAULT_REACT_SYSTEM_PROMPT_ID,
    ReActAgent,
)

logger = logging.getLogger(__name__)


# --- Concrete BaseAgent for testing (Unchanged) ---
class ConcreteBaseAgent(BaseAgent):
    async def run(self, goal: str, **kwargs: Any) -> Any:
        logger.info(f"ConcreteBaseAgent run called with goal: {goal}")
        return {"status": "concrete_run_executed", "goal": goal}


# --- BaseAgent Tests (Unchanged) ---
class TestBaseAgent:
    def test_base_agent_instantiation_success(self, mock_genie: MagicMock):
        agent_config = {"custom_param": "value"}
        agent = ConcreteBaseAgent(genie=mock_genie, agent_config=agent_config)
        assert agent.genie is mock_genie
        assert agent.agent_config == agent_config

    # ... other base agent tests remain the same ...
    def test_base_agent_instantiation_no_config(self, mock_genie: MagicMock):
        agent = ConcreteBaseAgent(genie=mock_genie)
        assert agent.genie is mock_genie
        assert agent.agent_config == {}

    def test_base_agent_instantiation_no_genie_raises_error(self):
        with pytest.raises(ValueError, match="A Genie instance is required"):
            ConcreteBaseAgent(genie=None)  # type: ignore

    @pytest.mark.asyncio()
    async def test_base_agent_teardown(self, mock_genie: MagicMock, caplog):
        caplog.set_level(logging.INFO)
        agent = ConcreteBaseAgent(genie=mock_genie)
        await agent.teardown()
        assert f"{agent.__class__.__name__} teardown initiated." in caplog.text


# --- ReActAgent Tests (Now uses the standardized mock_genie fixture) ---
class TestReActAgent:
    def test_react_agent_instantiation_defaults(self, mock_genie: MagicMock):
        agent = ReActAgent(genie=mock_genie)
        assert agent.max_iterations == DEFAULT_REACT_MAX_ITERATIONS
        assert agent.system_prompt_id == DEFAULT_REACT_SYSTEM_PROMPT_ID
    # ... other tests follow, using the provided mock_genie ...
    def test_react_agent_instantiation_custom_config(self, mock_genie: MagicMock):
        agent_config = {
            "max_iterations": 10,
            "system_prompt_id": "custom_react_prompt",
            "llm_provider_id": "custom_llm",
            "tool_formatter_id": "custom_formatter",
            "stop_sequences": ["Obs:"],
            "llm_retry_attempts": 2,
            "llm_retry_delay_seconds": 5.0,
        }
        agent = ReActAgent(genie=mock_genie, agent_config=agent_config)
        assert agent.max_iterations == 10
        assert agent.system_prompt_id == "custom_react_prompt"
        assert agent.llm_provider_id == "custom_llm"
        assert agent.tool_formatter_id == "custom_formatter"
        assert agent.stop_sequences == ["Obs:"]
        assert agent.llm_retry_attempts == 2
        assert agent.llm_retry_delay == 5.0

    @pytest.mark.asyncio()
    @pytest.mark.parametrize(
        ("llm_output", "expected_thought", "expected_action_str", "expected_answer"),
        [
            (
                'Thought: I need to use a tool.\nAction: MyTool[{"param": "value"}]',
                "I need to use a tool.",
                'MyTool[{"param": "value"}]',
                None,
            ),
            (
                "Thought: I have the answer.\nAnswer: The final answer is 42.",
                "I have the answer.",
                None,
                "The final answer is 42.",
            ),
            ("Thought: Just thinking.", "Just thinking.", None, None),
            ("Action: AnotherTool[]", None, "AnotherTool[{}]", None),
            ("Answer: Only an answer.", None, None, "Only an answer."),
            (
                "Thought: Malformed action.\nAction: BadTool[invalid_json",
                "Malformed action.",
                None,
                None,
            ),
            (
                "Thought: Empty params.\nAction: EmptyParamTool[]",
                "Empty params.",
                "EmptyParamTool[{}]",
                None,
            ),
        ],
    )
    async def test_parse_llm_reason_act_output(
        self,
        mock_genie: MagicMock,
        llm_output,
        expected_thought,
        expected_action_str,
        expected_answer,
    ):
        agent = ReActAgent(genie=mock_genie)
        thought, action_str, final_answer = agent._parse_llm_reason_act_output(
            llm_output, correlation_id="test-id"
        )
        assert thought == expected_thought
        assert action_str == expected_action_str
        assert final_answer == expected_answer

    @pytest.mark.asyncio()
    async def test_run_successful_with_final_answer(self, mock_genie: MagicMock):
        agent = ReActAgent(genie=mock_genie)
        mock_genie.llm.chat.return_value = {
            "message": {
                "content": "Thought: I know the answer.\nAnswer: The answer is 42."
            }
        }

        result = await agent.run(goal="What is the meaning of life?")

        assert result["status"] == "success"
        assert result["output"] == "The answer is 42."


# --- PlanAndExecuteAgent Tests (Now uses the standardized mock_genie fixture) ---
class TestPlanAndExecuteAgent:
    def test_plan_and_execute_agent_instantiation_defaults(self, mock_genie: MagicMock):
        agent = PlanAndExecuteAgent(genie=mock_genie)
        assert agent.planner_system_prompt_id == DEFAULT_PLANNER_SYSTEM_PROMPT_ID

    # ... other tests follow ...
    @pytest.mark.asyncio()
    async def test_generate_plan_success(self, mock_genie: MagicMock):
        agent = PlanAndExecuteAgent(genie=mock_genie)
        default_parsed_plan = PlanModelPydantic(
            plan=[
                PlannedStep(
                    step_number=1,
                    tool_id="tool1",
                    params={"p": 1},
                    reasoning="Step 1 reason",
                    output_variable_name="step1_out",
                )
            ],
            overall_reasoning="Overall plan reason",
        )
        mock_genie.llm.parse_output.return_value = default_parsed_plan

        plan = await agent._generate_plan(
            goal="Test plan generation", correlation_id="test-id"
        )

        assert plan is not None
        assert len(plan) == 1
        assert plan[0]["tool_id"] == "tool1"
        mock_genie.prompts.render_chat_prompt.assert_awaited_once()
        agent.genie.llm.chat.assert_awaited_once()
        agent.genie.llm.parse_output.assert_awaited_once()