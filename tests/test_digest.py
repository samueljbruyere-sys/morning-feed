"""Digest behaviour: routing, avoid list, collapsing, caps, and the
already-published guard that keeps an issue from repeating itself."""

from __future__ import annotations

from datetime import date

from morning_feed.digest import build_digest
from morning_feed.models import Item, Profile, Route, Section, Source
from morning_feed.storage import Storage

PROFILE = Profile(
    issue_title="Test Feed",
    register="technical",
    max_total=10,
    sections=(
        Section(id="agents", title="Agents", weight=3.0, max_items=2),
        Section(id="general", title="General", weight=1.0, max_items=3),
    ),
    routes=(Route(section="agents", keywords=("agent",)),),
    avoid=("crypto",),
)

DAY = date(2026, 12, 9)
NOW_ISO = "2026-12-09T10:00:00Z"


def source(source_id, section="general", weight=1.0):
    return Source(
        id=source_id,
        name=source_id,
        method="rss",
        url=f"https://{source_id}.test/feed",
        section=section,
        weight=weight,
    )


def add(storage, src, url, title, published="2026-12-09T02:00:00Z", summary="s", score=None):
    storage.write_item(
        src,
        Item(
            source_id=src.id,
            title=title,
            url=url,
            published_at=published,
            summary=summary,
            score=score,
        ),
        NOW_ISO,
    )


def payload(storage):
    """The structured digest the engine wrote, which is what an editor reads."""
    import json

    path = storage.digests_root / f"{DAY.isoformat()}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_routing_moves_matching_items():
    storage = Storage(_tmp())
    src = source("blog")
    add(storage, src, "https://a.test/1", "A new agent framework landed")
    add(storage, src, "https://a.test/2", "Some unrelated thing")

    build_digest(storage, PROFILE, DAY, fetch_content=False)
    sections = {section["id"]: section for section in payload(storage)["sections"]}
    assert "agents" in sections
    agent_titles = [item["title"] for item in sections["agents"]["items"]]
    assert agent_titles == ["A new agent framework landed"]


def test_avoid_list_drops_items():
    storage = Storage(_tmp())
    src = source("blog")
    add(storage, src, "https://a.test/1", "Crypto trading bot review")
    add(storage, src, "https://a.test/2", "Ordinary news")

    result = build_digest(storage, PROFILE, DAY, fetch_content=False)
    assert result["counts"]["excluded_avoid_list"] == 1
    assert result["counts"]["selected"] == 1


def test_same_url_from_two_sources_collapses():
    storage = Storage(_tmp())
    first = source("one", weight=1.0)
    second = source("two", weight=2.0)
    add(storage, first, "https://a.test/story?utm_source=one", "Big story")
    add(storage, second, "https://www.a.test/story", "Big story")

    result = build_digest(storage, PROFILE, DAY, fetch_content=False)
    assert result["counts"]["collapsed_duplicates"] == 1
    assert result["counts"]["selected"] == 1

    item = payload(storage)["sections"][0]["items"][0]
    assert item["source_id"] == "two"  # heavier source wins
    assert item["also_seen"] == ["one"]


def test_section_specific_sources_are_not_rerouted():
    profile = Profile(
        issue_title="Test Feed",
        register="technical",
        max_total=10,
        sections=PROFILE.sections
        + (Section(id="security", title="Security", weight=2.0, max_items=3),),
        routes=PROFILE.routes,
        avoid=(),
    )
    storage = Storage(_tmp())
    src = source("advisories", section="security")
    add(storage, src, "https://a.test/1", "Linux kernel agent vulnerability")

    build_digest(storage, profile, DAY, fetch_content=False)
    sections = {section["id"]: section for section in payload(storage)["sections"]}
    # A CISA-style advisory that mentions Linux and agents stays in security.
    assert set(sections) == {"security"}


def test_route_exclude_wins_over_keyword():
    profile = Profile(
        issue_title="Test Feed",
        register="technical",
        max_total=10,
        sections=PROFILE.sections,
        routes=(Route(section="agents", keywords=("agent",), exclude=("real estate",)),),
        avoid=(),
    )
    storage = Storage(_tmp())
    src = source("blog")
    add(storage, src, "https://a.test/1", "A real estate agent explains the market")

    build_digest(storage, profile, DAY, fetch_content=False)
    sections = {section["id"]: section for section in payload(storage)["sections"]}
    assert "agents" not in sections
    assert "general" in sections


def test_section_cap_is_respected():
    storage = Storage(_tmp())
    src = source("blog", section="agents")
    for index in range(5):
        add(storage, src, f"https://a.test/{index}", f"Agent thing {index}")

    result = build_digest(storage, PROFILE, DAY, fetch_content=False)
    assert result["counts"]["selected"] == 2  # agents.max_items


def test_per_source_cap_stops_one_source_dominating():
    profile = Profile(
        issue_title="Test Feed",
        register="technical",
        max_total=10,
        sections=(Section(id="agents", title="Agents", weight=3.0, max_items=5),),
        routes=(),
        avoid=(),
        max_per_source=2,
    )
    storage = Storage(_tmp())
    loud = source("loud", section="agents", weight=2.0)
    quiet = source("quiet", section="agents", weight=1.0)
    for index in range(4):
        add(storage, loud, f"https://loud.test/{index}", f"Loud agent post {index}")
    add(storage, quiet, "https://quiet.test/1", "Quiet agent post")

    result = build_digest(storage, profile, DAY, fetch_content=False)
    assert result["counts"]["selected"] == 3  # 2 from loud (cap) + 1 from quiet
    assert result["counts"]["dropped_for_source_cap"] == 2


def test_items_from_other_dates_are_ignored():
    storage = Storage(_tmp())
    src = source("blog")
    add(storage, src, "https://a.test/1", "Yesterday", published="2026-12-08T02:00:00Z")
    add(storage, src, "https://a.test/2", "Today", published="2026-12-09T02:00:00Z")

    result = build_digest(storage, PROFILE, DAY, fetch_content=False)
    assert result["counts"]["candidates_on_date"] == 1
    assert result["counts"]["selected"] == 1


def test_undated_items_land_on_their_ingest_date():
    storage = Storage(_tmp())
    src = source("blog")
    add(storage, src, "https://a.test/1", "No date here", published=None)

    result = build_digest(storage, PROFILE, DAY, fetch_content=False)
    assert result["counts"]["undated_assigned_to_ingest_date"] == 1
    assert result["counts"]["selected"] == 1


def test_second_run_does_not_repeat_items():
    storage = Storage(_tmp())
    src = source("blog")
    add(storage, src, "https://a.test/1", "Only once please")

    first = build_digest(storage, PROFILE, DAY, fetch_content=False)
    assert first["counts"]["selected"] == 1

    second = build_digest(storage, PROFILE, DAY, fetch_content=False)
    assert second["counts"]["selected"] == 0
    assert second["counts"]["excluded_already_emitted"] == 1


def _tmp():
    import tempfile
    from pathlib import Path

    return Path(tempfile.mkdtemp(prefix="mf-test-")) / "data"
