import re
from typing import Iterable


WHITESPACE_RE = re.compile(r"\s+")


def normalize_whitespace(text: str) -> str:
    cleaned = text.replace("\x00", " ")
    return WHITESPACE_RE.sub(" ", cleaned).strip()


def collapse_lines(lines: Iterable[str]) -> str:
    return "\n".join(line.strip() for line in lines if line and line.strip())


def truncate_text(text: str, limit: int) -> str:
    if limit <= 0:
        return ""
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."
