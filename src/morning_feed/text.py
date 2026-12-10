"""HTML to text, without dragging in a browser or a dependency."""

from __future__ import annotations

import html as html_module
import re
from html.parser import HTMLParser

_BLOCK_TAGS = {
    "p",
    "div",
    "li",
    "ul",
    "ol",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "tr",
    "blockquote",
    "section",
    "article",
}
_SKIP_TAGS = {"script", "style", "noscript", "svg", "head", "nav", "footer", "form", "iframe"}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.chunks: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
        if tag in _BLOCK_TAGS or tag == "br":
            self.chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
        if tag in _BLOCK_TAGS:
            self.chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip_depth:
            self.chunks.append(data)


def _collapse(text: str, keep_breaks: bool) -> str:
    text = html_module.unescape(text)
    if keep_breaks:
        text = re.sub(r"[ \t\r\f\v]+", " ", text)
        text = re.sub(r"\s*\n\s*", "\n", text)
        text = re.sub(r"\n{2,}", "\n", text)
        return text.strip()
    return re.sub(r"\s+", " ", text).strip()


def html_to_text(raw: str | None, max_chars: int = 800, keep_breaks: bool = False) -> str:
    """Strip tags, keep the words, stop before the newsletter signup.

    One line by default (summaries get embedded in Markdown lists); pass
    ``keep_breaks=True`` when storing readable article text.
    """
    if not raw:
        return ""
    parser = _TextExtractor()
    try:
        parser.feed(raw)
        parser.close()
        text = "".join(parser.chunks)
    except Exception:  # malformed markup: fall back to a blunt regex
        text = re.sub(r"<[^>]+>", " ", raw)
    text = _collapse(text, keep_breaks)
    if len(text) > max_chars:
        text = text[:max_chars].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return text


def extract_main_text(raw_html: str, max_chars: int = 6000) -> str:
    """Best-effort article text: prefer <article>/<main>, else the whole body.

    This is a dry-run-grade extractor. It will happily return a cookie banner
    if the page leads with one; the editorial pass is expected to notice.
    """
    if not raw_html:
        return ""
    candidate = ""
    for pattern in (r"<article\b[\s\S]*?</article>", r"<main\b[\s\S]*?</main>"):
        match = re.search(pattern, raw_html, flags=re.IGNORECASE)
        if match and len(match.group(0)) > len(candidate):
            candidate = match.group(0)
    if not candidate:
        body = re.search(r"<body\b[\s\S]*?</body>", raw_html, flags=re.IGNORECASE)
        candidate = body.group(0) if body else raw_html
    return html_to_text(candidate, max_chars=max_chars, keep_breaks=True)
