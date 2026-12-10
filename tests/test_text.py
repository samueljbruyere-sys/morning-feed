"""HTML to text."""

from __future__ import annotations

from morning_feed.text import extract_main_text, html_to_text


def test_html_to_text_strips_scripts_and_tags():
    raw = "<p>Hello <b>world</b></p><script>alert('nope')</script>"
    assert html_to_text(raw) == "Hello world"


def test_html_to_text_collapses_whitespace():
    assert html_to_text("<p>a\n\n   b</p>") == "a b"


def test_html_to_text_can_keep_breaks():
    assert html_to_text("<p>a</p><p>b</p>", keep_breaks=True) == "a\nb"


def test_html_to_text_truncates_with_ellipsis():
    text = html_to_text("<p>" + ("word " * 200) + "</p>", max_chars=50)
    assert text.endswith("…")
    assert len(text) <= 51


def test_html_to_text_handles_none():
    assert html_to_text(None) == ""


def test_extract_main_text_prefers_article():
    raw = (
        "<html><body><nav>menu menu menu</nav>"
        "<article><p>The actual story.</p></article>"
        "<footer>legal</footer></body></html>"
    )
    text = extract_main_text(raw)
    assert "The actual story." in text
    assert "menu" not in text
    assert "legal" not in text


def test_extract_main_text_falls_back_to_body():
    raw = "<html><body><div>Only thing here</div></body></html>"
    assert "Only thing here" in extract_main_text(raw)
