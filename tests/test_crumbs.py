"""Crumb and concept libraries."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from morning_feed.crumbs import (
    eligible_crumbs,
    load_concepts,
    load_crumbs,
    pick_for_date,
)
from morning_feed.errors import ConfigError

CRUMBS_YAML = """
crumbs:
  - id: one
    level: 1
    crumb: "First hook."
    concept: c1
    teaches: t1
    explain: e1
    spoiler_safe: true
  - id: two
    level: 3
    crumb: "Second hook."
    concept: c2
    teaches: t2
    explain: e2
    spoiler_safe: true
  - id: risky
    level: 2
    crumb: "Spoils the ending."
    concept: c3
    teaches: t3
    explain: e3
    spoiler_safe: false
"""

CONCEPTS_YAML = """
concepts:
  - id: a
    title: "A"
    body: "Body A"
    try: "Ask A"
  - id: b
    title: "B"
    body: "Body B"
    try: "Ask B"
"""


def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_load_crumbs(tmp_path):
    crumbs = load_crumbs(write(tmp_path, "crumbs.yaml", CRUMBS_YAML))
    assert [crumb.id for crumb in crumbs] == ["one", "two", "risky"]
    assert crumbs[1].level == 3
    assert crumbs[2].spoiler_safe is False


def test_load_concepts(tmp_path):
    concepts = load_concepts(write(tmp_path, "concepts.yaml", CONCEPTS_YAML))
    assert [concept.id for concept in concepts] == ["a", "b"]
    assert concepts[0].try_ask == "Ask A"


def test_duplicate_crumb_id_is_rejected(tmp_path):
    text = CRUMBS_YAML + """
  - id: one
    level: 1
    crumb: "Clash."
    concept: c
    teaches: t
    explain: e
    spoiler_safe: true
"""
    with pytest.raises(ConfigError, match="duplicate crumb id"):
        load_crumbs(write(tmp_path, "crumbs.yaml", text))


def test_level_out_of_range_is_rejected(tmp_path):
    text = CRUMBS_YAML.replace("level: 3", "level: 9")
    with pytest.raises(ConfigError, match="level must be"):
        load_crumbs(write(tmp_path, "crumbs.yaml", text))


def test_missing_field_is_rejected(tmp_path):
    text = CRUMBS_YAML.replace("    teaches: t2\n", "")
    with pytest.raises(ConfigError, match="missing 'teaches'"):
        load_crumbs(write(tmp_path, "crumbs.yaml", text))


def test_spoiler_safe_must_be_boolean(tmp_path):
    text = CRUMBS_YAML.replace("spoiler_safe: true", "spoiler_safe: yes please", 1)
    with pytest.raises(ConfigError, match="spoiler_safe"):
        load_crumbs(write(tmp_path, "crumbs.yaml", text))


def test_pick_is_deterministic_and_cycles(tmp_path):
    crumbs = load_crumbs(write(tmp_path, "crumbs.yaml", CRUMBS_YAML))
    day = date(2026, 12, 9)
    assert pick_for_date(crumbs, day) is pick_for_date(crumbs, day)

    seen = {pick_for_date(crumbs, day + timedelta(days=offset)).id for offset in range(len(crumbs))}
    assert seen == {crumb.id for crumb in crumbs}


def test_pick_handles_empty_library():
    assert pick_for_date([], date(2026, 12, 9)) is None


def test_eligible_crumbs_respects_level_and_spoilers(tmp_path):
    crumbs = load_crumbs(write(tmp_path, "crumbs.yaml", CRUMBS_YAML))
    assert [crumb.id for crumb in eligible_crumbs(crumbs, max_level=1)] == ["one"]
    assert [crumb.id for crumb in eligible_crumbs(crumbs, max_level=3)] == ["one", "two"]
    with_spoilers = eligible_crumbs(crumbs, max_level=3, spoiler_free=False)
    assert "risky" in {crumb.id for crumb in with_spoilers}
