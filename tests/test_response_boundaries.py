from types import SimpleNamespace

import pytest

from chat_text import assistant_answer, matches_request
from rates import convert_amount


@pytest.mark.parametrize("amount, rate", [(10**400, 1), (10**400, 1.0), (10**308, 2)])
def test_integer_conversion_overflow_uses_conversion_error_path(amount, rate):
    with pytest.raises(ValueError):
        convert_amount(amount, rate)


@pytest.mark.parametrize("selector", ["\ufe0f", "\U000e0100"])
def test_variation_selector_cannot_split_guard_keyword(selector):
    request = SimpleNamespace(type="human", content=f"A{selector}PI KEY")
    assert matches_request([request], ["API KEY"])


def test_variation_selector_alone_is_empty_but_visible_emoji_is_preserved():
    reply = SimpleNamespace(type="ai", content="\ufe0f")
    with pytest.raises(ValueError):
        assistant_answer({"messages": [reply]})
    reply.content = "\u2764\ufe0f"
    assert assistant_answer({"messages": [reply]}) == reply.content
