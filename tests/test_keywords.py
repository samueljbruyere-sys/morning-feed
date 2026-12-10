"""Keyword matching must respect word boundaries, or routing eats the furniture."""

from __future__ import annotations

from morning_feed.digest import keyword_hits


def test_short_keywords_do_not_match_inside_words():
    assert not keyword_hits("a salad riddled with sinister worms", "nist")
    assert not keyword_hits("the administration said", "nist")
    assert not keyword_hits("unistellar binoculars", "nist")
    assert not keyword_hits("an open source driver", "rce")
    assert not keyword_hits("law enforcement sources", "rce")
    assert not keyword_hits("chemical reagents", "agent")


def test_keywords_match_on_word_boundaries():
    assert keyword_hits("a new nist framework", "nist")
    assert keyword_hits("finding an RCE in IIS", "rce")
    assert keyword_hits("an AI agent for work", "agent")
    assert keyword_hits("coding agents are everywhere", "agent")
    assert keyword_hits("CVE-2026-145693 was added", "cve-")
    assert keyword_hits("a zero-day in the codec", "zero-day")


def test_multiword_and_phrase_keywords():
    assert keyword_hits("the eu ai act lands", "eu ai act")
    assert keyword_hits("tool-calling benchmarks", "tool-calling")
    # Exclusions are the router's job, not the matcher's: "agent" alone does
    # match here, and the route's exclude list is what vetoes it.
    assert keyword_hits("a real estate agent story", "agent")


def test_plural_suffix_is_allowed_but_not_arbitrary_prefixes():
    assert keyword_hits("advisories were published", "advisory") is False  # irregular plural
    assert keyword_hits("new advisories", "advisories") is True
    assert keyword_hits("subagent delegation", "agent") is False
