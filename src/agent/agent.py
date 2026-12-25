import json
import logging
from typing import Any
from src.exceptions.agent_exceptions import AgentError
from src.llm.llm_client import LLMClient

logger = logging.getLogger(__name__)

MAX_TURNS = 10


class Agent:
    def __init__(self, client: LLMClient):
        self.client = client

    def run_tool(self, tool_name: str, tool_input: dict) -> Any:
        # Logic should be implemented here when we actually have tools
        raise NotImplementedError(f"Unknown tool: {tool_name}")

    def run(self, messages: list[dict], tools: list[dict], system_prompt: str | None = None) -> str:
        for _ in range(MAX_TURNS):
            response = self.client.chat(messages=messages, tools=tools, system=system_prompt)

            logger.info(f"Stop reason: {response.stop_reason}")

            if response.stop_reason == "end_turn":
                if response.content:
                    messages.append({"role": "assistant", "content": response.content})
                return LLMClient.get_text(response)

            elif response.stop_reason == "tool_use":
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        try:
                            result = self.run_tool(block.name, block.input)
                            if not isinstance(result, str):
                                # Db rows contain Decimal and date; keep Cyrillic readable.
                                result = json.dumps(result, default=str, ensure_ascii=False)
                            logger.info(f"Tool call: {block.name} {block.input} -> {result}")
                            tool_results.append(
                                {
                                    "type": "tool_result",
                                    "tool_use_id": block.id,
                                    "content": result,
                                }
                            )
                        except Exception as e:
                            # Report the error to the model instead of crashing,
                            # so it can retry or explain the problem to the user.
                            logger.exception(f"Tool call failed: {block.name} {block.input}")
                            tool_results.append(
                                {
                                    "type": "tool_result",
                                    "tool_use_id": block.id,
                                    "content": str(e),
                                    "is_error": True,
                                }
                            )

                messages.append({"role": "assistant", "content": response.content})
                messages.append({"role": "user", "content": tool_results})

            else:
                # Any other stop reason, such as max_tokens or refusal.
                # Nothing in messages has changed, so stop here. Looping
                # again would pay for the same request over and over.
                raise AgentError(f"Stopped early: {response.stop_reason}")

        raise AgentError(f"No final answer after {MAX_TURNS} turns")

