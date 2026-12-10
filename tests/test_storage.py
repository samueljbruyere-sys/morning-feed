"""Storage behaviour: new vs seen-again, manifests, snapshots, emitted log."""

from __future__ import annotations

import json
from datetime import date

from morning_feed.models import Item, Source
from morning_feed.storage import Storage


def make_source(source_id="src", section="general", weight=1.0):
    return Source(
        id=source_id,
        name=source_id.upper(),
        method="rss",
        url=f"https://{source_id}.test/feed",
        section=section,
        weight=weight,
    )


def make_item(source_id="src", url="https://a.test/post", title="A post", published=None):
    return Item(
        source_id=source_id,
        title=title,
        url=url,
        published_at=published,
        summary="summary text",
        score=None,
    )


def test_write_item_new_then_update(tmp_path):
    storage = Storage(tmp_path / "data")
    source = make_source()

    is_new, meta = storage.write_item(source, make_item(), "2026-12-09T10:00:00Z")
    assert is_new is True
    assert meta["first_seen"] == "2026-12-09T10:00:00Z"

    is_new, meta = storage.write_item(source, make_item(), "2026-12-09T11:00:00Z")
    assert is_new is False
    assert meta["first_seen"] == "2026-12-09T10:00:00Z"
    assert meta["last_seen"] == "2026-12-09T11:00:00Z"

    lines = storage.manifest_path("src").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1  # manifest is append-only for *new* items


def test_write_item_keeps_better_summary(tmp_path):
    storage = Storage(tmp_path / "data")
    source = make_source()
    storage.write_item(source, make_item(), "2026-12-09T10:00:00Z")
    longer = make_item()
    longer = Item(
        source_id=longer.source_id,
        title=longer.title,
        url=longer.url,
        published_at=None,
        summary="a much longer summary than before",
    )
    _, meta = storage.write_item(source, longer, "2026-12-09T12:00:00Z")
    assert meta["summary"] == "a much longer summary than before"


def test_load_items_and_content_flag(tmp_path):
    storage = Storage(tmp_path / "data")
    source = make_source()
    _, meta = storage.write_item(source, make_item(), "2026-12-09T10:00:00Z")
    items = storage.load_items()
    assert len(items) == 1
    assert items[0].has_content is False

    storage.write_content("src", meta["item_id"], "the article body")
    assert storage.load_items()[0].has_content is True
    assert storage.read_content("src", meta["item_id"]) == "the article body"


def test_snapshot_merges_across_runs(tmp_path):
    storage = Storage(tmp_path / "data")
    day = date(2026, 12, 9)
    storage.write_snapshot("src", day, "run-1", [{"item_id": "a", "url": "u1"}])
    storage.write_snapshot("src", day, "run-2", [{"item_id": "b", "url": "u2"}])
    payload = json.loads(storage.snapshot_path("src", day).read_text(encoding="utf-8"))
    assert {entry["item_id"] for entry in payload["items"]} == {"a", "b"}
    assert payload["last_run"] == "run-2"


def test_emitted_log_round_trip(tmp_path):
    storage = Storage(tmp_path / "data")
    assert storage.load_emitted() == set()
    storage.append_emitted(
        date(2026, 12, 9),
        [{"normalized_url": "https://a.test/x", "item_id": "1", "source_id": "src"}],
    )
    assert storage.load_emitted() == {"https://a.test/x"}


def test_last_fetch_round_trip(tmp_path):
    storage = Storage(tmp_path / "data")
    assert storage.last_fetch("src") is None
    storage.record_fetch("src", "run-1", "2026-12-09T10:00:00Z")
    fetched = storage.last_fetch("src")
    assert fetched is not None and fetched.year == 2026


def test_date_coverage(tmp_path):
    storage = Storage(tmp_path / "data")
    source = make_source()
    storage.write_item(
        source,
        make_item(url="https://a.test/1", published="2026-12-08T01:00:00Z"),
        "2026-12-09T10:00:00Z",
    )
    storage.write_item(
        source,
        make_item(url="https://a.test/2", published="2026-12-09T01:00:00Z"),
        "2026-12-09T10:00:00Z",
    )
    assert storage.date_coverage() == {"2026-12-08": 1, "2026-12-09": 1}
