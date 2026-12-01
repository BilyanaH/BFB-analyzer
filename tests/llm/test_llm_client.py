from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import anthropic
import pytest

from src.exceptions.llm_exceptions import (
    LLMAPIError,
    LLMAuthenticationError,
    LLMConnectionError,
    LLMError,
)
from src.llm.llm_client import LLMClient

@pytest.fixture
def llm():
    with patch("src.llm.llm_client.Anthropic"):
        yield LLMClient(max_tokens=100) 

def fake_response(*blocks):
    return SimpleNamespace(content=list(blocks), stop_reason="end_turn")

def text_block(text):
    return SimpleNamespace(type="text", text=text)


def test_chat_sends_model_and_messages(llm):
    messages = [{"role": "user", "content": "Hello"}]

    llm.chat(messages)

    kwargs = llm.client.messages.create.call_args.kwargs
    assert kwargs["model"] == llm.model
    assert kwargs["max_tokens"] == 100
    assert kwargs["messages"] == messages
    assert "system" not in kwargs
    assert "tools" not in kwargs


def test_chat_adds_system_and_tools(llm):
    tools = [{"name": "get_price", "description": "...", "input_schema": {"type": "object"}}]

    llm.chat([{"role": "user", "content": "x"}], system="Be concise", tools=tools)

    kwargs = llm.client.messages.create.call_args.kwargs
    assert kwargs["system"] == "Be concise"
    assert kwargs["tools"] == tools


def test_chat_returns_api_response(llm):
    response = fake_response(text_block("hi"))
    llm.client.messages.create.return_value = response

    assert llm.chat([{"role": "user", "content": "x"}]) is response

def test_auth_error_becomes_llm_authentication_error(llm):
    llm.client.messages.create.side_effect = anthropic.AuthenticationError(
        "bad key", response=MagicMock(status_code=401), body=None
    )

    with pytest.raises(LLMAuthenticationError, match="ANTHROPIC_API_KEY"):
        llm.chat([{"role": "user", "content": "x"}])


def test_connection_error_becomes_llm_connection_error(llm):
    llm.client.messages.create.side_effect = anthropic.APIConnectionError(
        request=MagicMock()
    )

    with pytest.raises(LLMConnectionError, match="No connection"):
        llm.chat([{"role": "user", "content": "x"}])


def test_status_error_becomes_llm_api_error(llm):
    llm.client.messages.create.side_effect = anthropic.InternalServerError(
        "server down", response=MagicMock(status_code=500), body=None
    )

    with pytest.raises(LLMAPIError, match="500") as exc_info:
        llm.chat([{"role": "user", "content": "x"}])

    assert exc_info.value.status_code == 500


def test_specific_errors_are_llm_errors():
    assert issubclass(LLMAuthenticationError, LLMError)
    assert issubclass(LLMConnectionError, LLMError)
    assert issubclass(LLMAPIError, LLMError)


def test_ask_sends_prompt_as_user_message(llm):
    llm.client.messages.create.return_value = fake_response(text_block("hi"))

    llm.ask("Hello", system="Be concise")

    kwargs = llm.client.messages.create.call_args.kwargs
    assert kwargs["messages"] == [{"role": "user", "content": "Hello"}]
    assert kwargs["system"] == "Be concise"


def test_ask_returns_text(llm):
    llm.client.messages.create.return_value = fake_response(text_block("hi"))

    assert llm.ask("Hello") == "hi"


def test_get_text_joins_only_text_blocks():
    response = fake_response(
        SimpleNamespace(type="thinking", thinking="..."),
        text_block("Sopharma "),
        text_block("went up."),
        SimpleNamespace(type="tool_use", name="get_price", input={}),
    )
    assert LLMClient.get_text(response) == "Sopharma went up."


def test_get_text_empty_when_no_text():
    assert LLMClient.get_text(fake_response()) == ""


def test_add_messages_builds_history():
    messages = []
    LLMClient.add_user_message(messages, "Question")
    LLMClient.add_assistant_message(messages, "Answer")

    assert messages == [
        {"role": "user", "content": "Question"},
        {"role": "assistant", "content": "Answer"},
    ]



