from app.utils.text import normalize_whitespace, truncate_text


def test_normalize_whitespace_collapses_sequences():
    payload = "Hello\n\nWorld\t\tAgain"
    assert normalize_whitespace(payload) == "Hello World Again"


def test_truncate_text_short_strings():
    payload = "abc"
    assert truncate_text(payload, 10) == payload


def test_truncate_text_applies_suffix():
    payload = "abcdef"
    assert truncate_text(payload, 5) == "ab..."
