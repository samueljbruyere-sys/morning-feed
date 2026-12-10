"""Generic RSS/Atom adapter. Handles the messy majority of the internet."""

from __future__ import annotations

import feedparser

from ..errors import FetchError
from ..models import Item, Source
from ..text import html_to_text
from ..time_utils import iso, parse_iso, struct_to_iso
from .base import FetchContext, register

SUMMARY_CHARS = 700


def _entry_date(entry: dict) -> str | None:
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        value = struct_to_iso(entry.get(key))
        if value:
            return value
    for key in ("published", "updated", "created", "date"):
        raw = entry.get(key)
        parsed = parse_iso(raw if isinstance(raw, str) else None)
        if parsed:
            return iso(parsed)
    return None


def _entry_summary(entry: dict) -> str | None:
    raw = entry.get("summary") or entry.get("description")
    if not raw:
        contents = entry.get("content") or []
        if contents and isinstance(contents, list):
            raw = contents[0].get("value")
    text = html_to_text(raw, max_chars=SUMMARY_CHARS)
    return text or None


@register("rss")
def fetch(source: Source, ctx: FetchContext) -> list[Item]:
    if not source.url:
        raise FetchError(f"{source.id}: rss source has no url")
    response = ctx.http.get(source.url)
    parsed = feedparser.parse(response.content)

    if not parsed.entries:
        detail = ""
        if parsed.get("bozo") and parsed.get("bozo_exception"):
            detail = f" ({parsed.bozo_exception})"
        raise FetchError(f"{source.id}: feed parsed but contained no entries{detail}")

    max_items = int(source.options.get("max_items", 25))
    items: list[Item] = []
    for entry in parsed.entries[:max_items]:
        link = entry.get("link") or entry.get("id")
        title = html_to_text(entry.get("title"), max_chars=300)
        if not link or not title:
            continue
        items.append(
            Item(
                source_id=source.id,
                title=title,
                url=str(link),
                published_at=_entry_date(entry),
                summary=_entry_summary(entry),
                author=entry.get("author") or None,
                extra={
                    key: entry.get(key)
                    for key in ("tags", "comments")
                    if entry.get(key) is not None
                },
            )
        )
    return items
