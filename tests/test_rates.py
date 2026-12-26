import json
import runpy
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests

from rates import convert_amount, fetch_rate, parse_rate


@pytest.fixture
def get(monkeypatch):
    mock = Mock()
    monkeypatch.setattr(requests, "get", mock)
    return mock


def test_lookup_normalizes_codes_and_decodes_bom(get):
    get.return_value.content = b'\xef\xbb\xbf{\r\n"date":"2024-02-29","rate":0.005}\r\n'
    assert fetch_rate(" usd ", "krw") == {"date": "2024-02-29", "rate": 0.005}
    get.assert_called_once_with("https://api.frankfurter.dev/v2/rate/USD/KRW", timeout=10)
    get.return_value.raise_for_status.assert_called_once()


@pytest.mark.parametrize("code", [None, "", "US", "USDD", "USD/EUR", "１２３", "ßD"])
def test_invalid_codes_never_make_requests(code, get):
    with pytest.raises(ValueError):
        fetch_rate("USD", code)
    get.assert_not_called()


@pytest.mark.parametrize("change", [
    {"date": "2023-02-29"}, {"date": "20240101"}, {"date": None},
    {"base": "EUR"}, {"quote": "JPY"}, {"rate": True}, {"rate": "123"},
    {"rate": None}, {"rate": -1}, {"rate": 0}, {"rate": float("nan")},
    {"rate": float("inf")}, {"rate": 10**400},
])
def test_invalid_fields(change):
    raw = json.dumps({"date": "2024-01-01", "rate": 1200, **change}).encode()
    with pytest.raises(ValueError):
        parse_rate(raw, "USD", "KRW")


@pytest.mark.parametrize("raw", [b"", b"[]", b"{}", b"null", b"\xff", b"<html>"])
def test_malformed_body(raw):
    with pytest.raises(ValueError):
        parse_rate(raw, "USD", "KRW")


def test_conversion_boundaries():
    assert convert_amount(0.0, 1200) == 0
    assert convert_amount(1.25, 1200) == 1500
    for amount in (-1, float("nan"), float("inf"), 1e308):
        with pytest.raises(ValueError):
            convert_amount(amount, 1200)


def test_tool_does_not_forward_errors(monkeypatch, get):
    monkeypatch.setitem(sys.modules, "langchain.tools", SimpleNamespace(tool=lambda f: f))
    lookup = runpy.run_module("tools")["get_rates"]
    get.return_value.content = b'{"date":"2024-02-29","rate":1200}'
    assert json.loads(lookup("USD", "KRW"))["rate"] == 1200
    error = "환율 정보를 조회할 수 없습니다."
    get.return_value.raise_for_status.side_effect = requests.HTTPError()
    assert lookup("USD", "KRW") == error
    get.return_value.raise_for_status.side_effect = None
    get.return_value.content = b"invalid"
    assert lookup("USD", "KRW") == error
    get.side_effect = requests.Timeout()
    assert lookup("USD", "KRW") == error
