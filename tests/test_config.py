"""Config loading and its refusal to guess."""

from __future__ import annotations

import pytest

from morning_feed.config import load_profile, load_sources, validate_sources_against_profile
from morning_feed.errors import ConfigError


def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


MINIMAL_PROFILE = """
issue_title: "Test"
register: technical
max_total: 10
sections:
  - id: agents
    title: "Agents"
    weight: 2.0
    max_items: 3
  - id: general
    title: "General"
    weight: 1.0
    max_items: 2
routing:
  - section: agents
    keywords: [agent]
avoid: [crypto]
"""


def test_load_sources_reads_entries(tmp_path):
    path = write(
        tmp_path,
        "sources.yaml",
        """
defaults:
  options:
    max_items: 5
sources:
  - id: one
    method: rss
    url: https://one.test/feed
    section: agents
  - id: two
    method: github_releases
    url: https://github.com/a/b
    section: general
    enabled: false
    notes: "parked"
    options:
      repo: a/b
""",
    )
    sources = load_sources(path)
    assert [source.id for source in sources] == ["one", "two"]
    assert sources[0].options["max_items"] == 5  # from defaults
    assert sources[1].options["repo"] == "a/b"
    assert sources[1].enabled is False
    assert sources[1].notes == "parked"


def test_load_sources_rejects_duplicate_ids(tmp_path):
    path = write(
        tmp_path,
        "sources.yaml",
        """
sources:
  - {id: dup, method: rss, url: https://a.test, section: general}
  - {id: dup, method: rss, url: https://b.test, section: general}
""",
    )
    with pytest.raises(ConfigError, match="duplicate source id"):
        load_sources(path)


def test_load_sources_rejects_unknown_method(tmp_path):
    path = write(
        tmp_path,
        "sources.yaml",
        "sources:\n  - {id: x, method: telepathy, url: https://a.test, section: general}\n",
    )
    with pytest.raises(ConfigError, match="unknown method"):
        load_sources(path)


def test_load_sources_rejects_missing_file(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_sources(tmp_path / "nope.yaml")


def test_load_profile(tmp_path):
    profile = load_profile(write(tmp_path, "profile.yaml", MINIMAL_PROFILE))
    assert profile.issue_title == "Test"
    assert profile.max_total == 10
    assert [section.id for section in profile.sections] == ["agents", "general"]
    assert profile.routes[0].keywords == ("agent",)
    assert profile.avoid == ("crypto",)


def test_profile_rejects_route_to_unknown_section(tmp_path):
    broken = MINIMAL_PROFILE.replace("section: agents\n    keywords", "section: nope\n    keywords")
    with pytest.raises(ConfigError, match="unknown section"):
        load_profile(write(tmp_path, "profile.yaml", broken))


def test_validate_sources_against_profile_flags_bad_section(tmp_path):
    sources_path = write(
        tmp_path,
        "sources.yaml",
        "sources:\n  - {id: x, method: rss, url: https://a.test, section: nowhere}\n",
    )
    profile = load_profile(write(tmp_path, "profile.yaml", MINIMAL_PROFILE))
    warnings = validate_sources_against_profile(load_sources(sources_path), profile)
    assert warnings and "unknown section" in warnings[0]


def test_validate_sources_flags_enabled_source_without_url(tmp_path):
    sources_path = write(
        tmp_path,
        "sources.yaml",
        "sources:\n  - {id: x, method: rss, section: general}\n",
    )
    profile = load_profile(write(tmp_path, "profile.yaml", MINIMAL_PROFILE))
    warnings = validate_sources_against_profile(load_sources(sources_path), profile)
    assert any("no url" in warning for warning in warnings)
