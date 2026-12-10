"""URL normalization and item ids."""

from __future__ import annotations

from morning_feed.urls import item_id_for, normalize_url


def test_normalize_strips_tracking_and_www():
    messy = "https://www.Example.com/post/?utm_source=hn&utm_medium=web&id=7#comments"
    assert normalize_url(messy) == "https://example.com/post?id=7"


def test_normalize_sorts_query_and_drops_fragment():
    assert normalize_url("https://a.test/x?b=2&a=1#top") == "https://a.test/x?a=1&b=2"


def test_normalize_collapses_http_https_and_trailing_slash():
    assert normalize_url("http://a.test/x/") == normalize_url("https://a.test/x")


def test_normalize_keeps_non_default_port():
    assert normalize_url("https://a.test:8443/x") == "https://a.test:8443/x"


def test_normalize_handles_empty():
    assert normalize_url("") == ""


def test_item_id_is_stable_across_cosmetic_variants():
    first = item_id_for("https://www.example.com/a/?utm_source=rss")
    second = item_id_for("http://example.com/a")
    assert first == second
    assert len(first) == 12
