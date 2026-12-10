"""RSS adapter against a fixture feed. No network, no excuses."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from morning_feed.adapters.rss import fetch
from morning_feed.errors import FetchError
from morning_feed.models import Source

FIXTURE = Path(__file__).parent / "fixtures" / "sample_feed.xml"


class FakeResponse:
    def __init__(self, content: bytes) -> None:
        self.content = content
        self.text = content.decode("utf-8", "replace")


class FakeHttp:
    def __init__(self, content: bytes) -> None:
        self.content = content

    def get(self, url, **kwargs):
        return FakeResponse(self.content)


def make_ctx(content: bytes):
    return SimpleNamespace(
        http=FakeHttp(content),
        run_id="test",
        now=datetime(2026, 12, 9, tzinfo=timezone.utc),
    )


def make_source(max_items=25):
    return Source(
        id="sample",
        name="Sample",
        method="rss",
        url="https://sample.test/feed",
        section="general",
        options={"max_items": max_items},
    )


def test_fetch_parses_items():
    items = fetch(make_source(), make_ctx(FIXTURE.read_bytes()))
    assert len(items) == 2  # third entry has no link and is skipped
    first = items[0]
    assert first.title == "First post"
    assert first.url == "https://sample.test/first"
    assert first.published_at == "2026-12-09T03:00:00Z"
    assert "<b>" not in (first.summary or "")  # HTML stripped
    assert "bold" in (first.summary or "")


def test_fetch_respects_max_items():
    items = fetch(make_source(max_items=1), make_ctx(FIXTURE.read_bytes()))
    assert len(items) == 1


def test_fetch_raises_on_empty_feed():
    empty = b"<?xml version='1.0'?><rss version='2.0'><channel></channel></rss>"
    try:
        fetch(make_source(), make_ctx(empty))
    except FetchError as exc:
        assert "no entries" in str(exc)
    else:
        raise AssertionError("expected FetchError")


def test_fetch_requires_url():
    source = Source(id="x", name="x", method="rss", url="", section="general")
    try:
        fetch(source, make_ctx(b""))
    except FetchError as exc:
        assert "no url" in str(exc)
    else:
        raise AssertionError("expected FetchError")
