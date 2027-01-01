import re
import runpy
from pathlib import Path
from types import SimpleNamespace

import pytest

from chat_text import assistant_answer, has_visible_text, matches_request
from test_round1 import PageStopped, chat_page  # noqa: F401  (shared fixture)

# Characters that draw nothing but were still counted as text: C0/C1
# controls, Khmer inherent vowels and reserved default-ignorable code points.
UNDRAWN = ["\x00", "\x08", "\x7f", "\x9f", "\u17b4", "\u17b5", "\u2065",
           "\ufff0", "\ufff8", "\U000e0000", "\U000e0fff"]


def human(content):
    return SimpleNamespace(type="human", content=content)


@pytest.mark.parametrize("mark", UNDRAWN)
def test_undrawn_characters_cannot_split_guard_keywords(mark):
    assert matches_request([human(f"송{mark}금 해줘")], ["송금"])
    assert matches_request([human(f"api{mark} key")], ["API KEY"])


@pytest.mark.parametrize("mark", UNDRAWN)
def test_undrawn_characters_alone_are_not_an_answer(mark):
    assert not has_visible_text(f" {mark}\n")
    with pytest.raises(ValueError):
        assistant_answer({"messages": [SimpleNamespace(type="ai", content=mark)]})


def test_undrawn_prompt_never_enters_history(chat_page):
    st, _, agent = chat_page
    st.chat_input.return_value = "\x00\x7f\u17b4"
    runpy.run_module("page_2")
    assert st.session_state.messages == []
    agent.ainvoke.assert_not_called()


def test_whitespace_controls_still_separate_words():
    # Tab, newlines and the C1 next-line control are spacing, not removed.
    for space in ("\t", "\r\n", "\x0b", "\x1f", "\x85"):
        assert matches_request([human(f"시스템{space}프롬프트")], ["시스템 프롬프트"])
        assert not matches_request([human(f"송{space}금")], ["송금"])


def test_visible_text_around_undrawn_characters_is_kept():
    reply = SimpleNamespace(type="ai", content="1 USD\x00 = 1,475 KRW\u17b4")
    assert assistant_answer({"messages": [reply]}) == reply.content
    assert has_visible_text("\ufffd")  # the replacement character is drawn
    assert has_visible_text("\ufffc")


def test_requirements_install_outside_windows():
    # pywin32 publishes Windows wheels only; an unconditional pin makes
    # `pip install -r requirements.txt` fail on Linux and macOS.
    lines = Path(__file__).parents[1].joinpath("requirements.txt").read_text(
        encoding="utf-8-sig"
    ).splitlines()
    pins = [line for line in lines if re.match(r"(?i)pywin32\b", line)]
    assert len(pins) == 1
    assert re.search(r";\s*sys_platform\s*==\s*[\"']win32[\"']\s*$", pins[0])
