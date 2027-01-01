import json
import logging
from typing import Any
from src.agent.tools import TOOL_FUNCTIONS
from src.exceptions.agent_exceptions import AgentError
from src.llm.llm_client import LLMClient

logger = logging.getLogger(__name__)

MAX_TURNS = 10


class Agent:
    def __init__(self, client: LLMClient):
        self.client = client

    def run_tool(self, tool_name: str, tool_input: dict) -> Any:
        if tool_name not in TOOL_FUNCTIONS:
            raise NotImplementedError(f"Unknown tool: {tool_name}")
        return TOOL_FUNCTIONS[tool_name](**tool_input)

    def execute_tools(self, tool_blocks: list) -> list[dict]:
        """Run every tool call and return their tool_result blocks."""
        results = []
        for block in tool_blocks:
            result = {"type": "tool_result", "tool_use_id": block.id}
            try:
                tool_result = self.run_tool(block.name, block.input)
                result["content"] = self.normalize_result(tool_result)
                logger.info(f"Tool call: {block.name} {block.input} -> {result['content']}")
            except Exception as e:
                # Report the error to the model instead of crashing,
                # so it can retry or explain the problem to the user.
                logger.exception(f"Tool call failed: {block.name} {block.input}")
                result["content"] = str(e)
                result["is_error"] = True
            results.append(result)
        return results

    def normalize_result(self, result: Any) -> str:
        """Convert a tool result to the string the API expects."""
        if isinstance(result, str):
            return result
        # Db rows contain Decimal and date; keep Cyrillic readable.
        return json.dumps(result, default=str, ensure_ascii=False)

    def run(self, messages: list[dict], tools: list[dict], system_prompt: str | None = None) -> str:
        for turn in range(1, MAX_TURNS + 1):
            response = self.client.chat(messages=messages, tools=tools, system=system_prompt)

            logger.info(f"Stop reason: {response.stop_reason}")

            if response.stop_reason == "end_turn":
                if response.content:
                    messages.append({"role": "assistant", "content": response.content})
                return LLMClient.get_text(response)

            elif response.stop_reason == "tool_use":
                if turn == MAX_TURNS:
                    # The model would never see these results, so don't run the tools.
                    break
                tool_blocks = [block for block in response.content if block.type == "tool_use"]
                tool_results = self.execute_tools(tool_blocks)
                messages.append({"role": "assistant", "content": response.content})
                messages.append({"role": "user", "content": tool_results})

            else:
                # Any other stop reason, such as max_tokens or refusal.
                # Nothing in messages has changed, so stop here. Looping
                # again would pay for the same request over and over.
                raise AgentError(f"Stopped early: {response.stop_reason}")

        raise AgentError(f"No final answer after {MAX_TURNS} turns")


