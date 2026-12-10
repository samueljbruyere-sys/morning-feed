"""The deterministic OpenUI Lang generator and its page renderer."""

from __future__ import annotations

import json

from morning_feed.openui import digest_to_openui, program_stats, q
from morning_feed.render import render_digest

PAYLOAD = {
    "date": "2026-12-09",
    "profile": {"issue_title": "Morning Feed", "register": "technical"},
    "counts": {
        "candidates_on_date": 10,
        "selected": 2,
        "collapsed_duplicates": 1,
        "dropped_for_source_cap": 3,
        "dropped_for_total_cap": 0,
        "excluded_avoid_list": 0,
        "content_fetched_ok": 2,
        "content_fetch_failed": 0,
        "undated_assigned_to_ingest_date": 0,
    },
    "sections": [
        {
            "id": "agents",
            "title": "AI Agents & Devtools",
            "weight": 3.0,
            "items": [
                {
                    "item_id": "a1",
                    "source_id": "hn_frontpage",
                    "source_name": "Hacker News",
                    "title": 'A "quoted" title with a backslash \\ in it',
                    "url": "https://example.test/story?utm_source=hn",
                    "published_at": "2026-12-09T05:18:41Z",
                    "summary": "Line one.\n\nLine two with 'quotes'.",
                    "score": 412,
                    "also_seen": ["ars_technica"],
                },
                {
                    "item_id": "a2",
                    "source_id": "simon_willison",
                    "source_name": "Simon Willison",
                    "title": "A second item",
                    "url": "https://example.test/second",
                    "published_at": "2026-12-09T01:02:03Z",
                    "summary": "",
                    "content_preview": "Fallback content text.",
                    "score": None,
                    "also_seen": [],
                },
            ],
        }
    ],
    "silent_sources": ["krebs", "project_zero"],
}


def test_q_neutralises_anything_that_could_break_a_string():
    quoted = q("He said \"hi\" and 'bye' \\ with\nnewlines\tand tabs")
    assert quoted.startswith('"') and quoted.endswith('"')
    body = quoted[1:-1]
    assert '"' not in body  # straight double quotes are gone
    assert "'" not in body  # straight single quotes are gone
    assert "\\" not in body
    assert "\n" not in body and "\t" not in body


def test_program_shape():
    program = digest_to_openui(PAYLOAD)
    lines = program.splitlines()
    assert lines[0].startswith("root = Card([")
    stats = program_stats(program)
    assert stats["has_root"] == 1
    assert stats["duplicate_names"] == 0
    assert stats["buttons"] == 6  # three per item, two items
    assert stats["open_url"] == 2
    assert stats["to_assistant"] == 4


def test_program_is_deterministic():
    assert digest_to_openui(PAYLOAD) == digest_to_openui(PAYLOAD)


def test_program_avoids_the_favicon_component():
    program = digest_to_openui(PAYLOAD)
    assert "sources" not in program.split("root =", 1)[1].split("=", 1)[0]
    assert "Card([header" in program  # no second argument passed to Card
    assert "google.com" not in program


def test_feedback_buttons_carry_the_item_title():
    program = digest_to_openui(PAYLOAD)
    assert "more like this: A \u201dquoted\u201d title" in program
    assert "less like this: A \u201dquoted\u201d title" in program


def test_missing_summary_falls_back_to_content_then_to_a_sentence():
    program = digest_to_openui(PAYLOAD)
    assert "Fallback content text." in program


def test_render_writes_program_and_page(tmp_path):
    result = render_digest(PAYLOAD, tmp_path)
    program = tmp_path / "feed-2026-12-09.oui"
    page = tmp_path / "feed-2026-12-09.html"
    assert program.exists() and page.exists()
    assert result["stats"]["statements"] > 10

    html = page.read_text(encoding="utf-8")
    assert "vendor/openui-bundle.min.js" in html
    assert "open_url" in html  # the host opens links itself
    assert "morning-feed-feedback" in html  # feedback stays local
    # the program is embedded as JSON, and `</` must not appear raw
    embedded = html.split('type="application/json">', 1)[1].split("</script>", 1)[0]
    assert json.loads(embedded) == program.read_text(encoding="utf-8")


def test_render_escapes_script_terminators(tmp_path):
    payload = json.loads(json.dumps(PAYLOAD))
    payload["sections"][0]["items"][0]["title"] = "danger </script> and <!-- comment -->"
    render_digest(payload, tmp_path)
    html = (tmp_path / "feed-2026-12-09.html").read_text(encoding="utf-8")
    embedded = html.split('type="application/json">', 1)[1].split("</script>", 1)[0]
    assert "</script>" not in embedded
    assert json.loads(embedded).endswith("\n")


def test_render_reports_missing_bundle(tmp_path):
    result = render_digest(PAYLOAD, tmp_path)
    assert result["missing_bundle_files"] == [
        "vendor/openui-bundle.min.js",
        "vendor/openui-styles.css",
    ]


def test_plain_english_register_drops_the_funnel_lede():
    payload = json.loads(json.dumps(PAYLOAD))
    payload["profile"]["register"] = "plain_english"
    program = digest_to_openui(payload)
    assert "candidates →" not in program
    assert "things worth a look" in program
    assert "2 things" in program
    assert "item(s)" not in program


def test_technical_register_keeps_the_funnel_lede():
    program = digest_to_openui(PAYLOAD)
    assert "candidates →" in program
    assert "item(s)" in program


def test_boxes_render_and_crumbs_never_do():
    payload = json.loads(json.dumps(PAYLOAD))
    payload["boxes"] = [
        {"id": "did_today", "title": "What I did today", "body": "I checked things."}
    ]
    payload["crumb"] = {
        "id": "sleeper",
        "crumb": "Your phone already knows the sleeper must awaken.",
    }
    program = digest_to_openui(payload)
    assert "What I did today" in program
    assert "I checked things." in program
    assert "sleeper" not in program
