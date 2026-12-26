from types import SimpleNamespace

import pytest

from chat_text import assistant_answer, matches_request
from rates import convert_amount


@pytest.mark.parametrize("mark", ["\u200c", "\u200d", "\u2060", "\u200e"])
def test_format_controls_do_not_split_keywords_or_make_visible_answers(mark):
    request = SimpleNamespace(type="human", content=f"송{mark}금")
    assert matches_request([request], ["송금"])
    reply = SimpleNamespace(type="ai", content=f" {mark}\n")
    with pytest.raises(ValueError):
        assistant_answer({"messages": [reply]})


def test_preserve_joiner_in_visible_answer():
    reply = SimpleNamespace(type="ai", content="👩\u200d💻")
    assert assistant_answer({"messages": [reply]}) == reply.content


@pytest.mark.parametrize("rate", [0, -1, True])
def test_conversion_rejects_invalid_rates(rate):
    with pytest.raises(ValueError):
        convert_amount(10.0, rate)
