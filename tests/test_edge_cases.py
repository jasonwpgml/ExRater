import unicodedata
from types import SimpleNamespace

import pytest

from chat_text import assistant_answer, matches_request
from rates import convert_amount


@pytest.mark.parametrize("text, keyword", [
    ("A\u200bPI KEY", "API KEY"),
    (unicodedata.normalize("NFD", "송금해줘"), "송금"),
])
def test_visually_identical_guard_keywords(text, keyword):
    assert matches_request([SimpleNamespace(type="human", content=text)], [keyword])


def test_invisible_answer_is_empty():
    reply = SimpleNamespace(type="ai", content=" \ufeff\n\u200b")
    with pytest.raises(ValueError):
        assistant_answer({"messages": [reply]})


def test_positive_conversion_cannot_silently_underflow_to_zero():
    with pytest.raises(ValueError):
        convert_amount(5e-324, 0.005)
