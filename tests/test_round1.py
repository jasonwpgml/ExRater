import runpy
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest
import requests

from chat_text import assistant_answer, matches_request
from rates import convert_amount


@pytest.mark.parametrize("amount", [True, False, None, "12"])
def test_invalid_amount_uses_conversion_error_path(amount):
    with pytest.raises(ValueError):
        convert_amount(amount, 1.5)


@pytest.mark.parametrize("extra", [
    b"NaN", b"Infinity", b"-Infinity", b"1e999",
    b'"\\ud800"',
], ids=["nan", "inf", "negative-inf", "overflow", "lone-surrogate"])
def test_tool_handles_unserializable_metadata(monkeypatch, extra):
    monkeypatch.setitem(sys.modules, "langchain.tools", SimpleNamespace(tool=lambda f: f))
    lookup = runpy.run_module("tools")["get_rates"]
    response = Mock(content=b'{"date":"2024-01-01","rate":1,"extra":' + extra + b'}')
    monkeypatch.setattr(requests, "get", Mock(return_value=response))
    assert lookup("USD", "KRW") == "환율 정보를 조회할 수 없습니다."


@pytest.mark.parametrize("mark", ["\u034f", "\u180b", "\u180f"])
def test_invisible_combining_marks_in_chat(mark):
    request = SimpleNamespace(type="human", content=f"송{mark}금")
    assert matches_request([request], ["송금"])
    with pytest.raises(ValueError):
        assistant_answer({"messages": [SimpleNamespace(type="ai", content=mark)]})


class PageStopped(Exception):
    pass


class Session(dict):
    __getattr__ = dict.get
    __setattr__ = dict.__setitem__


@pytest.fixture
def chat_page(monkeypatch):
    st = MagicMock(session_state=Session(), stop=Mock(side_effect=PageStopped))
    st.selectbox.return_value = "gpt-4o"
    st.chat_input.return_value = None
    client = Mock()
    client.get_tools = AsyncMock(return_value=[])
    reply = SimpleNamespace(type="ai", content="ok")
    agent = Mock(ainvoke=AsyncMock(return_value={"messages": [reply]}))
    for name, module in {
        "streamlit": st,
        "dotenv": Mock(),
        "langchain.agents": SimpleNamespace(create_agent=Mock(return_value=agent)),
        "langchain.chat_models": Mock(),
        "middlewares": Mock(),
        "langchain_mcp_adapters.client": SimpleNamespace(MultiServerMCPClient=Mock(return_value=client)),
        "langchain_mcp_adapters.sessions": Mock(),
    }.items():
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic")
    monkeypatch.setenv("PUBLIC_DATA_API_KEY", "synthetic")
    return st, client, agent


def test_mcp_startup_failure_stops_cleanly_and_can_retry(chat_page):
    st, client, agent = chat_page
    client.get_tools.side_effect = FileNotFoundError("private-path")
    with pytest.raises(PageStopped):
        runpy.run_module("page_2")
    st.error.assert_called_once()
    assert "private-path" not in str(st.error.call_args)
    assert "agent_model" not in st.session_state
    client.get_tools.side_effect = None
    runpy.run_module("page_2")
    assert st.session_state.agent is agent


def test_invisible_prompt_never_enters_history(chat_page):
    st, _, agent = chat_page
    st.chat_input.return_value = " \ufeff\r\n\u200b"
    runpy.run_module("page_2")
    assert st.session_state.messages == []
    agent.ainvoke.assert_not_called()


def test_deep_response_uses_page_error_path(monkeypatch):
    st = Mock(stop=Mock(side_effect=PageStopped))
    st.selectbox.side_effect = ["USD", "KRW"]
    st.number_input.return_value = 1.0
    st.button.return_value = True
    monkeypatch.setitem(sys.modules, "streamlit", st)
    monkeypatch.setattr("rates.json.loads", Mock(side_effect=RecursionError))
    response = Mock(content=b"[]")
    monkeypatch.setattr(requests, "get", Mock(return_value=response))
    with pytest.raises(PageStopped):
        runpy.run_module("page_1")
    st.error.assert_called_once()
    st.metric.assert_not_called()


def test_invocation_error_does_not_display_provider_details(chat_page):
    st, _, agent = chat_page
    st.chat_input.return_value = "USD"
    agent.ainvoke.side_effect = RuntimeError("private-provider-details")
    with pytest.raises(PageStopped):
        runpy.run_module("page_2")
    st.error.assert_called_once()
    assert "private-provider-details" not in str(st.error.call_args)


def test_model_startup_failure_stops_before_mcp(chat_page):
    st, client, _ = chat_page
    init = sys.modules["langchain.chat_models"].init_chat_model
    init.side_effect = ValueError("private-model-details")
    with pytest.raises(PageStopped):
        runpy.run_module("page_2")
    st.error.assert_called_once()
    assert "private-model-details" not in str(st.error.call_args)
    client.get_tools.assert_not_awaited()
    assert "agent_model" not in st.session_state


def test_chat_loads_first_key_after_utf8_bom(chat_page, monkeypatch):
    st, client, _ = chat_page
    monkeypatch.delenv("OPENAI_API_KEY")

    def load_synthetic_config(encoding="utf-8"):
        line = b"\xef\xbb\xbfOPENAI_API_KEY=synthetic\r\n".decode(encoding)
        name, value = line.rstrip().split("=")
        monkeypatch.setenv(name, value)

    sys.modules["dotenv"].load_dotenv.side_effect = load_synthetic_config
    runpy.run_module("page_2")
    st.error.assert_not_called()
    client.get_tools.assert_awaited_once()


@pytest.mark.parametrize("error", [
    UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid"),
    PermissionError("private-path"),
])
def test_config_read_failure_stops_before_startup(chat_page, error):
    st, client, _ = chat_page
    sys.modules["dotenv"].load_dotenv.side_effect = error
    with pytest.raises(PageStopped):
        runpy.run_module("page_2")
    st.error.assert_called_once()
    assert "private-path" not in str(st.error.call_args)
    client.get_tools.assert_not_awaited()


@pytest.mark.parametrize("name", ["OPENAI_API_KEY", "PUBLIC_DATA_API_KEY"])
def test_blank_key_stops_before_startup(chat_page, monkeypatch, name):
    st, client, _ = chat_page
    monkeypatch.setenv(name, " \t ")
    with pytest.raises(PageStopped):
        runpy.run_module("page_2")
    st.error.assert_called_once()
    client.get_tools.assert_not_awaited()


def test_invalid_unicode_reply_never_reaches_streamlit(chat_page):
    st, _, agent = chat_page
    st.chat_input.return_value = "USD"
    reply = SimpleNamespace(type="ai", content="USD \ud800")
    agent.ainvoke.return_value = {"messages": [reply]}
    with pytest.raises(PageStopped):
        runpy.run_module("page_2")
    st.markdown.assert_called_once_with("USD")
    st.error.assert_called_once()


@pytest.mark.parametrize("amount", [None, float("nan"), -1.0])
def test_invalid_amount_stops_before_lookup(monkeypatch, amount):
    st = Mock(stop=Mock(side_effect=PageStopped))
    st.selectbox.side_effect = ["USD", "KRW"]
    st.number_input.return_value = amount
    st.button.return_value = True
    monkeypatch.setitem(sys.modules, "streamlit", st)
    get = Mock(side_effect=requests.Timeout())
    monkeypatch.setattr(requests, "get", get)
    with pytest.raises(PageStopped):
        runpy.run_module("page_1")
    st.error.assert_called_once()
    get.assert_not_called()
