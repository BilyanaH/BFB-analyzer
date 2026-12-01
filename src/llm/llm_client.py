import os
import anthropic

from dotenv import load_dotenv
from anthropic import Anthropic

from src.exceptions.llm_exceptions import (
    LLMAPIError,
    LLMAuthenticationError,
    LLMConnectionError,
)

DEFAULT_MODEL = "claude-haiku-5-5"
DEFAULT_MAX_TOKENS = 8000


class LLMClient:

    def __init__(self, max_tokens: int = DEFAULT_MAX_TOKENS) -> None:
        load_dotenv()
        self.client = Anthropic()
        self.model = os.getenv("MODEL_NAME", DEFAULT_MODEL)
        self.max_tokens = max_tokens

    def chat(
        self,
        messages: list[dict],
        system: str | None = None,
        tools: list[dict] | None = None,
        max_tokens: int | None = None,
    ):
        params = {
            "model": self.model,
            "max_tokens": max_tokens or self.max_tokens,
            "messages": messages
        }

        if system:
            params["system"] = system
        if tools:
            params["tools"] = tools
        try:
            return self.client.messages.create(**params)
        except anthropic.AuthenticationError as e:
            raise LLMAuthenticationError("Invalid ANTHROPIC_API_KEY") from e
        except anthropic.APIConnectionError as e:
            raise LLMConnectionError("No connection to the Claude API") from e
        except anthropic.APIStatusError as e:
            raise LLMAPIError(f"API error {e.status_code}: {e.message}",
                              e.status_code) from e

    def ask(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int | None = None,
    ) -> str:
        messages = []
        self.add_user_message(messages, prompt)
        response = self.chat(messages, system=system, max_tokens=max_tokens)
        return self.get_text(response)

    @staticmethod
    def get_text(response) -> str:
        return "".join(block.text for block in response.content
                       if block.type == "text")

    @staticmethod
    def add_user_message(messages: list[dict], content: str | list) -> None:
        user_message = {"role": "user", "content": content}
        messages.append(user_message)

    @staticmethod
    def add_assistant_message(messages: list[dict],
                              content: str | list) -> None:
        assistant_message = {"role": "assistant", "content": content}
        messages.append(assistant_message)
