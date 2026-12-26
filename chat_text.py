import unicodedata


_INVISIBLE_SPACES = str.maketrans("", "", "\ufeff\u200b")


def message_text(content) -> str:
    if isinstance(content, str):
        return content
    parts = []
    if isinstance(content, list):
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") in ("text", "output_text"):
                if isinstance(block.get("text"), str):
                    parts.append(block["text"])
    return "".join(parts)


def matches_request(messages, keywords) -> bool:
    if not messages or getattr(messages[-1], "type", None) != "human":
        return False
    text = message_text(getattr(messages[-1], "content", None))
    text = unicodedata.normalize("NFC", text.translate(_INVISIBLE_SPACES))
    text = " ".join(text.casefold().split())
    return any(keyword.casefold() in text for keyword in keywords)


def assistant_answer(response) -> str:
    messages = response.get("messages") if isinstance(response, dict) else None
    if not isinstance(messages, list) or not messages:
        raise ValueError("답변 메시지가 없습니다.")
    if getattr(messages[-1], "type", None) != "ai":
        raise ValueError("답변 메시지가 없습니다.")
    answer = message_text(getattr(messages[-1], "content", None))
    if not answer.translate(_INVISIBLE_SPACES).strip():
        raise ValueError("답변 내용이 비어 있습니다.")
    return answer
