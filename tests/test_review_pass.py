import logging
import os
import runpy
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import dotenv as real_dotenv
import pytest
import requests

from chat_text import assistant_answer, has_visible_text, matches_request
from rates import convert_amount, format_number
from test_round1 import PageStopped, chat_page  # noqa: F401  (shared fixture)


def human(content):
    return SimpleNamespace(type="human", content=content)


def load_from(path):
    """Real python-dotenv parsing, pointed at a synthetic file."""
    return SimpleNamespace(
        load_dotenv=lambda **options: real_dotenv.load_dotenv(path, **options)
    )


# --- .env encodings -------------------------------------------------------


@pytest.mark.parametrize("raw", [
    "OPENAI_API_KEY=synthetic\r\n".encode("utf-16-le"),  # no BOM: NUL bytes
    "OPENAI_API_KEY=synthetic\r\n".encode("utf-16"),  # PowerShell 5.1 `>`
    "OPENAI_API_KEY=값\r\n".encode("cp949"),
], ids=["utf16-no-bom", "utf16-bom", "cp949"])
def test_non_utf8_config_file_stops_with_message(chat_page, monkeypatch, tmp_path, raw):
    st, client, _ = chat_page
    path = tmp_path / ".env"
    path.write_bytes(raw)
    monkeypatch.delenv("OPENAI_API_KEY")
    monkeypatch.setitem(sys.modules, "dotenv", load_from(path))
    with pytest.raises(PageStopped):
        runpy.run_module("page_2")
    st.error.assert_called_once()
    assert "UTF-8" in str(st.error.call_args)
    client.get_tools.assert_not_awaited()


def test_real_parser_reads_bom_and_crlf_config(chat_page, monkeypatch, tmp_path):
    st, client, _ = chat_page
    path = tmp_path / ".env"
    path.write_bytes(
        b"\xef\xbb\xbfOPENAI_API_KEY=synthetic-a\r\nPUBLIC_DATA_API_KEY=synthetic-b\r\n"
    )
    monkeypatch.delenv("OPENAI_API_KEY")
    monkeypatch.delenv("PUBLIC_DATA_API_KEY")
    monkeypatch.setitem(sys.modules, "dotenv", load_from(path))
    runpy.run_module("page_2")
    st.error.assert_not_called()
    assert os.environ["OPENAI_API_KEY"] == "synthetic-a"
    assert os.environ["PUBLIC_DATA_API_KEY"] == "synthetic-b"
    client.get_tools.assert_awaited_once()


def test_padded_keys_are_trimmed_before_use(chat_page, monkeypatch):
    st, _, _ = chat_page
    monkeypatch.setenv("OPENAI_API_KEY", " synthetic-a \r")
    monkeypatch.setenv("PUBLIC_DATA_API_KEY", "\tsynthetic-b ")
    runpy.run_module("page_2")
    st.error.assert_not_called()
    assert os.environ["OPENAI_API_KEY"] == "synthetic-a"
    client_class = sys.modules["langchain_mcp_adapters.client"].MultiServerMCPClient
    connections = client_class.call_args.args[0]
    assert connections["korea-realestate"]["env"] == {
        "PUBLIC_DATA_API_KEY": "synthetic-b"
    }


# --- hidden failures stay diagnosable --------------------------------------


def test_chat_failure_is_logged_but_not_displayed(chat_page, caplog):
    st, _, agent = chat_page
    st.chat_input.return_value = "USD"
    agent.ainvoke.side_effect = RuntimeError("provider-details")
    with caplog.at_level(logging.ERROR), pytest.raises(PageStopped):
        runpy.run_module("page_2")
    assert "provider-details" not in str(st.error.call_args)
    assert "provider-details" in caplog.text


def test_startup_failure_is_logged_but_not_displayed(chat_page, caplog):
    st, client, _ = chat_page
    client.get_tools.side_effect = FileNotFoundError("missing-server")
    with caplog.at_level(logging.ERROR), pytest.raises(PageStopped):
        runpy.run_module("page_2")
    assert "missing-server" not in str(st.error.call_args)
    assert "missing-server" in caplog.text


def test_config_failure_log_names_error_type_only(chat_page, caplog):
    st, _, _ = chat_page
    sys.modules["dotenv"].load_dotenv.side_effect = PermissionError("private-path")
    with caplog.at_level(logging.ERROR), pytest.raises(PageStopped):
        runpy.run_module("page_2")
    assert "PermissionError" in caplog.text
    assert "private-path" not in caplog.text


@pytest.fixture
def lookup_page(monkeypatch):
    st = Mock(stop=Mock(side_effect=PageStopped))
    st.selectbox.side_effect = ["USD", "KRW"]
    st.number_input.return_value = 3.0
    st.button.return_value = True
    monkeypatch.setitem(sys.modules, "streamlit", st)
    get = Mock()
    monkeypatch.setattr(requests, "get", get)
    return st, get


def test_lookup_failure_is_logged_but_not_displayed(lookup_page, caplog):
    st, get = lookup_page
    get.side_effect = requests.ConnectionError("network-details")
    with caplog.at_level(logging.ERROR), pytest.raises(PageStopped):
        runpy.run_module("page_1")
    assert "network-details" not in str(st.error.call_args)
    assert "network-details" in caplog.text


# --- amounts ----------------------------------------------------------------


@pytest.mark.parametrize("amount, rate, total", [
    (3.0, 0.1, 0.3), (1.1, 1.1, 1.21), (3, 1350.5, 4051.5), (0.07, 100, 7.0),
])
def test_conversion_has_no_binary_float_artifacts(amount, rate, total):
    assert convert_amount(amount, rate) == total


@pytest.mark.parametrize("value, text", [
    (1e16, "10,000,000,000,000,000"), (1.3505e19, "13,505,000,000,000,000,000"),
    (1e-07, "0.0000001"), (1350.5, "1,350.5"), (3.0, "3.0"), (1200, "1,200"),
    (0.0, "0.0"), (-0.0, "0.0"), (-1234.5, "-1,234.5"),
])
def test_numbers_are_grouped_without_exponent_notation(value, text):
    assert format_number(value) == text


@pytest.mark.parametrize("value", [None, True, "1", float("nan"), float("inf")])
def test_format_number_rejects_non_finite_or_non_numeric(value):
    with pytest.raises(ValueError):
        format_number(value)


def test_lookup_page_shows_plain_grouped_amounts(lookup_page):
    st, get = lookup_page
    st.number_input.return_value = 3e16
    get.return_value.content = b'{"date":"2024-02-29","rate":0.1}'
    runpy.run_module("page_1")
    st.error.assert_not_called()
    st.metric.assert_any_call("환율", "1 USD = 0.1 KRW")
    st.metric.assert_any_call("선택한 기준 통화 금액", "30,000,000,000,000,000 USD")
    st.metric.assert_any_call("환산 금액", "3,000,000,000,000,000.0 KRW")


# --- guardrail text -----------------------------------------------------------


@pytest.mark.parametrize("text, keyword", [
    ("ＡＰＩ\u3000ＫＥＹ 알려줘", "API KEY"),  # fullwidth letters and ideographic space
    ("API\u3164KEY", "API KEY"),  # Hangul filler renders as a space
    ("시스템\u2800프롬프트", "시스템 프롬프트"),
    ("ａｐｉ\u00a0Ｋｅｙ", "API KEY"),
])
def test_compatibility_spellings_match_guard_keywords(text, keyword):
    assert matches_request([human(text)], [keyword])


def test_ordinary_requests_still_pass_guards():
    for text in ("USD KRW 환율", "APIKEY", "송 금", "ＵＳＤ 환율"):
        assert not matches_request([human(text)], ["API KEY", "송금", "이체"])


@pytest.mark.parametrize("blank", ["\u3164", "\u115f\u1160", "\uffa0 \u2800\n"])
def test_blank_glyphs_are_not_visible_text(chat_page, blank):
    st, _, agent = chat_page
    assert not has_visible_text(blank)
    with pytest.raises(ValueError):
        assistant_answer({"messages": [SimpleNamespace(type="ai", content=blank)]})
    st.chat_input.return_value = blank
    runpy.run_module("page_2")
    assert st.session_state.messages == []
    agent.ainvoke.assert_not_called()


def test_hangul_text_is_still_visible():
    assert has_visible_text("환율\u3164")
