"""The client brief: trimming, boxes, unknowns, and the crumb that must not leak."""

from __future__ import annotations

from datetime import date

import pytest

from morning_feed.brief import brief_skeleton, build_brief, load_client_profile
from morning_feed.crumbs import load_concepts, load_crumbs
from morning_feed.errors import ConfigError
from morning_feed.openui import digest_to_openui

PROFILE_YAML = """
client_name: unknown
issue_title: "Morning Brief"
register: plain_english
length: short
max_items: 3
sections: [agents, linux]
local_radar: unknown
arabic: unknown
voice: unknown
humour: light
boundaries: []
interests: []
teach_explicitly: true
crumbs: true
crumb_level: 1
"""

CRUMBS_YAML = """
crumbs:
  - id: sleeper
    level: 1
    crumb: "Your phone already knows the sleeper must awaken."
    concept: wake words
    teaches: how a wake word works
    explain: "It is a Dune line."
    spoiler_safe: true
"""

CONCEPTS_YAML = """
concepts:
  - id: agents
    title: "What an agent actually is"
    body: "A chatbot answers. An agent does things."
    try: "Ask it what it did today."
"""

DIGEST = {
    "date": "2026-12-09",
    "profile": {"issue_title": "Morning Feed", "register": "technical"},
    "counts": {
        "candidates_on_date": 40,
        "excluded_avoid_list": 2,
        "collapsed_duplicates": 1,
        "dropped_for_source_cap": 5,
        "dropped_for_total_cap": 0,
        "undated_assigned_to_ingest_date": 0,
    },
    "sections": [
        {
            "id": "agents",
            "title": "AI Agents & Devtools",
            "items": [
                {
                    "item_id": "a1",
                    "source_id": "hn_frontpage",
                    "source_name": "Hacker News",
                    "title": "Agent thing one",
                    "url": "https://example.test/1",
                    "published_at": "2026-12-09T05:00:00Z",
                    "summary": "### Highlights\n\nSomething happened.",
                    "score": 100,
                    "also_seen": [],
                },
                {
                    "item_id": "a2",
                    "source_id": "hn_frontpage",
                    "source_name": "Hacker News",
                    "title": "Agent thing two",
                    "url": "https://example.test/2",
                    "published_at": "2026-12-09T04:00:00Z",
                    "summary": "Second thing.",
                    "score": 50,
                    "also_seen": [],
                },
            ],
        },
        {
            "id": "linux",
            "title": "Linux & Desktop",
            "items": [
                {
                    "item_id": "l1",
                    "source_id": "phoronix",
                    "source_name": "Phoronix",
                    "title": "Kernel thing",
                    "url": "https://example.test/3",
                    "published_at": "2026-12-09T03:00:00Z",
                    "summary": "Kernel news.",
                    "score": None,
                    "also_seen": [],
                }
            ],
        },
        {
            "id": "manitoba",
            "title": "SE Manitoba Radar",
            "items": [
                {
                    "item_id": "m1",
                    "source_id": "cbc_manitoba",
                    "source_name": "CBC Manitoba",
                    "title": "Local thing",
                    "url": "https://example.test/4",
                    "published_at": "2026-12-09T02:00:00Z",
                    "summary": "Local news.",
                    "score": None,
                    "also_seen": [],
                }
            ],
        },
    ],
    "silent_sources": ["krebs", "project_zero"],
    "failed_sources_last_run": [],
}


@pytest.fixture()
def pieces(tmp_path):
    profile_path = tmp_path / "client-profile.yaml"
    profile_path.write_text(PROFILE_YAML, encoding="utf-8")
    crumbs_path = tmp_path / "crumbs.yaml"
    crumbs_path.write_text(CRUMBS_YAML, encoding="utf-8")
    concepts_path = tmp_path / "concepts.yaml"
    concepts_path.write_text(CONCEPTS_YAML, encoding="utf-8")
    return (
        load_client_profile(profile_path),
        load_crumbs(crumbs_path),
        load_concepts(concepts_path),
    )


def test_profile_reports_unknowns(pieces):
    profile, _, _ = pieces
    assert set(profile.unknowns) == {"client_name", "local_radar", "arabic", "voice"}
    assert profile.is_known("humour") is True


def test_profile_requires_sections(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("client_name: unknown\nsections: []\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="sections"):
        load_client_profile(path)


def test_brief_trims_to_profile_sections_and_cap(pieces):
    profile, crumbs, concepts = pieces
    payload = build_brief(DIGEST, profile, crumbs, concepts, date(2026, 12, 9))

    section_ids = [section["id"] for section in payload["sections"]]
    assert section_ids == ["agents", "linux"]  # manitoba is not in the profile
    assert payload["counts"]["selected"] == 3  # the cap, not 4
    assert "Local thing" not in str(payload)


def test_brief_has_the_three_boxes(pieces):
    profile, crumbs, concepts = pieces
    payload = build_brief(DIGEST, profile, crumbs, concepts, date(2026, 12, 9))
    box_ids = [box["id"] for box in payload["boxes"]]
    assert box_ids == ["did_today", "one_thing", "no_guilt"]

    did_today = payload["boxes"][0]["body"]
    # Three sources contributed to the full digest (including the local section
    # he does not see) plus two silent ones: the box reports the real harvest.
    assert "checked 5 sources" in did_today
    assert "kept 3 item(s)" in did_today

    one_thing = payload["boxes"][1]
    assert one_thing["title"].startswith("One thing to know:")
    assert "Try:" in one_thing["body"]


def test_crumb_is_in_the_payload_but_never_rendered(pieces):
    profile, crumbs, concepts = pieces
    payload = build_brief(DIGEST, profile, crumbs, concepts, date(2026, 12, 9))

    assert payload["crumb"]["id"] == "sleeper"
    program = digest_to_openui(payload)
    assert "sleeper must awaken" not in program
    assert payload["crumb"]["crumb"] not in program


def test_skeleton_shows_the_crumb_to_the_editor_only(pieces):
    profile, crumbs, concepts = pieces
    payload = build_brief(DIGEST, profile, crumbs, concepts, date(2026, 12, 9))
    skeleton = brief_skeleton(payload, profile)

    assert "Crumb — editor only, never printed" in skeleton
    assert payload["crumb"]["crumb"] in skeleton
    assert "Do not explain it" in skeleton
    assert "still unknown" in skeleton.lower()


def test_teaching_can_be_switched_off(pieces):
    profile, crumbs, concepts = pieces
    quiet = type(profile)(**{**profile.__dict__, "teach_explicitly": False})
    payload = build_brief(DIGEST, quiet, crumbs, concepts, date(2026, 12, 9))
    assert [box["id"] for box in payload["boxes"]] == ["did_today", "no_guilt"]


def test_crumbs_can_be_switched_off(pieces):
    profile, crumbs, concepts = pieces
    quiet = type(profile)(**{**profile.__dict__, "crumbs": False})
    payload = build_brief(DIGEST, quiet, crumbs, concepts, date(2026, 12, 9))
    assert payload["crumb"] is None


def test_summaries_are_flattened_and_headings_stripped(pieces):
    profile, crumbs, concepts = pieces
    payload = build_brief(DIGEST, profile, crumbs, concepts, date(2026, 12, 9))
    first = payload["sections"][0]["items"][0]
    assert "###" not in first["summary"]
    assert "\n" not in first["summary"]
    assert first["summary"].startswith("Highlights")
