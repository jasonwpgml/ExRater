import unicodedata


def _is_invisible(char: str) -> bool:
    category = unicodedata.category(char)
    return (
        category == "Cf"
        # C0/C1 controls draw nothing; tab and newlines stay as whitespace.
        or (category == "Cc" and not char.isspace())
        # Variation selectors are nonspacing marks, not Unicode format controls.
        or char in "\u034f\u180f"
        or "\u180b" <= char <= "\u180d"
        or "\ufe00" <= char <= "\ufe0f"
        # Remaining default-ignorable code points: Khmer inherent vowels and
        # the reserved ones, which have no format-control category yet.
        or char in "\u17b4\u17b5\u2065"
        or "\ufff0" <= char <= "\ufff8"
        or "\U000e0000" <= char <= "\U000e0fff"
    )


def _without_format_controls(text: str) -> str:
    return "".join(char for char in text if not _is_invisible(char))


# Letters and symbols that render as empty space (Hangul fillers, blank Braille).
_BLANK_GLYPHS = dict.fromkeys(map(ord, "\u115f\u1160\u3164\uffa0\u2800"), " ")


def has_visible_text(text: str) -> bool:
    return bool(_without_format_controls(text).translate(_BLANK_GLYPHS).strip())


def message_text(content, *, include_input=False) -> str:
    if isinstance(content, str):
        return content
    parts = []
    if isinstance(content, list):
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and (
                block.get("type") in ("text", "output_text")
                or (include_input and block.get("type") == "input_text")
            ):
                if isinstance(block.get("text"), str):
                    parts.append(block["text"])
    return "".join(parts)


def matches_request(messages, keywords) -> bool:
    if not messages or getattr(messages[-1], "type", None) != "human":
        return False
    text = message_text(getattr(messages[-1], "content", None), include_input=True)
    # NFKC also folds fullwidth and other compatibility spellings of a keyword.
    text = unicodedata.normalize("NFKC", _without_format_controls(text))
    text = " ".join(text.translate(_BLANK_GLYPHS).casefold().split())
    return any(keyword.casefold() in text for keyword in keywords)


def assistant_answer(response) -> str:
    messages = response.get("messages") if isinstance(response, dict) else None
    if not isinstance(messages, list) or not messages:
        raise ValueError("답변 메시지가 없습니다.")
    if getattr(messages[-1], "type", None) != "ai":
        raise ValueError("답변 메시지가 없습니다.")
    answer = message_text(getattr(messages[-1], "content", None))
    if not has_visible_text(answer):
        raise ValueError("답변 내용이 비어 있습니다.")
    answer.encode("utf-8")  # Streamlit cannot render unpaired surrogates.
    return answer
