from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from src.agent.agent import MAX_TURNS, Agent
from src.exceptions.agent_exceptions import AgentError


def response(stop_reason, *blocks):
    return SimpleNamespace(stop_reason=stop_reason, content=list(blocks))


def text(value):
    return SimpleNamespace(type="text", text=value)


def tool_use(id="call_1"):
    return SimpleNamespace(type="tool_use", name="list_companies", input={}, id=id)


@pytest.fixture
def client():
    return MagicMock()


def test_returns_final_answer_and_saves_it(client):
    client.chat.return_value = response("end_turn", text("Hello "), text("world"))
    messages = [{"role": "user", "content": "Hi"}]

    answer = Agent(client).run(messages, tools=[])

    assert answer == "Hello world"
    assert messages[-1]["role"] == "assistant"


def test_tool_result_is_sent_back_as_json(client):
    client.chat.side_effect = [
        response("tool_use", tool_use()),
        response("end_turn", text("done")),
    ]
    agent = Agent(client)
    agent.run_tool = MagicMock(
        return_value=[{"name": "Софарма", "price": Decimal("3.26"), "listed": date(1998, 11, 27)}]
    )
    messages = []

    assert agent.run(messages, tools=[]) == "done"
    assert messages[1]["content"] == [{
        "type": "tool_result",
        "tool_use_id": "call_1",
        "content": '[{"name": "Софарма", "price": "3.26", "listed": "1998-11-27"}]',
    }]


def test_tool_error_is_sent_back_to_model(client):
    client.chat.side_effect = [
        response("tool_use", tool_use()),
        response("end_turn", text("sorry")),
    ]
    agent = Agent(client)
    agent.run_tool = MagicMock(side_effect=ValueError("bad ticker"))
    messages = []

    assert agent.run(messages, tools=[]) == "sorry"
    result = messages[1]["content"][0]
    assert result["is_error"] is True
    assert result["content"] == "bad ticker"


def test_parallel_tool_calls_get_one_result_each(client):
    client.chat.side_effect = [
        response("tool_use", tool_use("call_1"), tool_use("call_2")),
        response("end_turn", text("done")),
    ]
    agent = Agent(client)
    agent.run_tool = MagicMock(return_value="ok")
    messages = []

    agent.run(messages, tools=[])

    assert [r["tool_use_id"] for r in messages[1]["content"]] == ["call_1", "call_2"]


def test_other_stop_reason_raises(client):
    client.chat.return_value = response("max_tokens", text("partial"))

    with pytest.raises(AgentError):
        Agent(client).run([], tools=[])


def test_stops_after_max_turns_without_running_last_tools(client):
    client.chat.return_value = response("tool_use", tool_use())
    agent = Agent(client)
    agent.run_tool = MagicMock(return_value="ok")

    with pytest.raises(AgentError):
        agent.run([], tools=[])

    assert client.chat.call_count == MAX_TURNS
    assert agent.run_tool.call_count == MAX_TURNS - 1


def test_run_tool_calls_the_tool_function(client):
    tool = MagicMock(return_value=[{"ticker": "SFA"}])

    with patch.dict("src.agent.agent.TOOL_FUNCTIONS", {"some_tool": tool}):
        result = Agent(client).run_tool("some_tool", {"ticker": "SFA"})

    assert result == [{"ticker": "SFA"}]
    tool.assert_called_once_with(ticker="SFA")


def test_run_tool_rejects_unknown_tool(client):
    with pytest.raises(NotImplementedError):
        Agent(client).run_tool("no_such_tool", {})
