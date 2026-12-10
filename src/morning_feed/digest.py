"""Digest: turn a pile of stored items into a ranked, de-duplicated skeleton.

The output is deliberately machine-shaped. A human (or an agent following
.agents/skills/morning-feed-editor) writes the actual issue from it. The
skeleton never editorializes, because a machine that writes prose is a
machine that hallucinates headlines.
"""

from __future__ import annotations

import functools
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Any

from .http import Http
from .models import Profile, Source, StoredItem
from .storage import Storage
from .text import extract_main_text
from .time_utils import iso, utc_now

CONTENT_PREVIEW_CHARS = 1500


def _title_key(title: str) -> str:
    tokens = re.findall(r"[a-z0-9]+", (title or "").lower())
    return " ".join(tokens[:12])


def _engagement(item: StoredItem) -> float:
    """A gentle nudge, not a popularity contest."""
    score = item.score
    if score is None:
        return 1.0
    if item.method == "hn_api":
        return min(1.6, 0.7 + float(score) / 400.0)
    if item.method in {"github_search", "github_releases"}:
        return min(1.6, 0.7 + float(score) / 1500.0)
    return 1.0


def _haystack(item: StoredItem) -> str:
    return f"{item.title} {item.summary or ''}".lower()


@functools.lru_cache(maxsize=512)
def _keyword_pattern(keyword: str) -> re.Pattern[str]:
    """Compile a keyword into a word-boundary pattern.

    Plain substring matching is a trap: "nist" matches "si*nist*er" and
    "admi*nist*ration", "rce" matches "sou*rce*" and "enfo*rce*ment", and
    "agent" matches "re*agent*s". Boundaries on the alphanumeric ends fix
    that; an optional plural suffix keeps "agents" matching "agent".
    Keywords that end in punctuation (e.g. "cve-") skip the trailing
    boundary so they still match "CVE-2026-145693".
    """
    needle = keyword.lower()
    prefix = r"(?<![a-z0-9])" if needle[:1].isalnum() else ""
    suffix = r"(?:s|es)?(?![a-z0-9])" if needle[-1:].isalnum() else ""
    return re.compile(prefix + re.escape(needle) + suffix)


def keyword_hits(haystack: str, keyword: str) -> bool:
    return _keyword_pattern(keyword).search(haystack.lower()) is not None


def _route(item: StoredItem, profile: Profile) -> str:
    """Keyword routing, but only for items from routable sources.

    Section-specific sources keep their section: a CISA advisory that mentions
    Linux belongs in security, and a CBC Manitoba story about "policy" is not
    an AI governance story.
    """
    if not item.routable:
        return item.section
    haystack = _haystack(item)
    for route in profile.routes:
        if any(keyword_hits(haystack, keyword) for keyword in route.exclude):
            continue
        for keyword in route.keywords:
            if keyword_hits(haystack, keyword):
                return route.section
    return item.section


def _avoid_hit(item: StoredItem, profile: Profile) -> str | None:
    haystack = _haystack(item)
    for keyword in profile.avoid:
        if keyword_hits(haystack, keyword):
            return keyword
    return None


def _pick_representative(group: list[StoredItem]) -> StoredItem:
    def rank(item: StoredItem) -> tuple[float, int, float]:
        return (item.source_weight, len(item.summary or ""), _engagement(item))

    return max(group, key=rank)


def _collapse(items: list[StoredItem]) -> tuple[list[StoredItem], int]:
    """Collapse identical URLs and identical titles across sources."""
    by_url: dict[str, list[StoredItem]] = {}
    for item in items:
        key = item.normalized_url or item.item_id
        by_url.setdefault(key, []).append(item)

    merged: list[StoredItem] = []
    by_title: dict[str, StoredItem] = {}
    collapsed = 0

    for group in by_url.values():
        representative = _pick_representative(group)
        representative.also_seen = sorted(
            {other.source_id for other in group if other.source_id != representative.source_id}
        )
        collapsed += len(group) - 1

        title_key = _title_key(representative.title)
        if title_key and title_key in by_title:
            keeper = by_title[title_key]
            keeper.also_seen = sorted(
                set(keeper.also_seen) | set(representative.also_seen) | {representative.source_id}
            )
            collapsed += 1
            continue
        if title_key:
            by_title[title_key] = representative
        merged.append(representative)

    return merged, collapsed


def _latest_run_failures(storage: Storage) -> list[str]:
    if not storage.runs_root.exists():
        return []
    reports = sorted(storage.runs_root.glob("run-*.json"))
    if not reports:
        return []
    try:
        payload = json.loads(reports[-1].read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    failures = []
    for result in payload.get("results", []):
        if not result.get("ok") and not result.get("skipped") and result.get("error"):
            failures.append(f"{result['source_id']} ({result['error']})")
    return failures


def _fetch_one(item: StoredItem, http: Http) -> tuple[StoredItem, str | None, str | None]:
    try:
        response = http.get(item.url)
        text = extract_main_text(response.text)
        if not text.strip():
            return item, None, "page fetched but no text extracted"
        return item, text, None
    except Exception as exc:  # content fetching is best-effort by definition
        return item, None, f"{type(exc).__name__}: {exc}"


def build_digest(
    storage: Storage,
    profile: Profile,
    on: date,
    *,
    sources: list[Source] | None = None,
    top: int | None = None,
    fetch_content: bool = True,
    http: Http | None = None,
) -> dict[str, Any]:
    now = utc_now()
    everything = storage.load_items()

    on_date = [item for item in everything if item.effective_date == on]
    undated = [item for item in on_date if not item.published_at]

    emitted = storage.load_emitted()
    fresh = [item for item in on_date if item.normalized_url not in emitted]
    excluded_emitted = len(on_date) - len(fresh)

    avoided: list[tuple[StoredItem, str]] = []
    kept: list[StoredItem] = []
    for item in fresh:
        keyword = _avoid_hit(item, profile)
        if keyword:
            avoided.append((item, keyword))
        else:
            kept.append(item)

    for item in kept:
        item.section = _route(item, profile)

    collapsed_items, collapsed_count = _collapse(kept)

    section_scores = {section.id: section.weight for section in profile.sections}
    for item in collapsed_items:
        item.extra = dict(item.extra or {})
        item.extra["_score"] = round(
            section_scores.get(item.section, 1.0) * item.source_weight * _engagement(item), 4
        )

    selected: list[StoredItem] = []
    dropped_for_source_cap = 0
    for section in profile.sections:
        bucket = [item for item in collapsed_items if item.section == section.id]
        bucket.sort(
            key=lambda item: (item.extra["_score"], item.published_at or "", item.title),
            reverse=True,
        )
        taken = 0
        per_source: dict[str, int] = {}
        for item in bucket:
            if taken >= section.max_items:
                break
            if per_source.get(item.source_id, 0) >= profile.max_per_source:
                dropped_for_source_cap += 1
                continue
            selected.append(item)
            per_source[item.source_id] = per_source.get(item.source_id, 0) + 1
            taken += 1

    max_total = top or profile.max_total
    dropped_for_cap = 0
    if len(selected) > max_total:
        selected.sort(key=lambda item: item.extra["_score"], reverse=True)
        dropped_for_cap = len(selected) - max_total
        selected = selected[:max_total]

    content_ok = content_failed = 0
    if fetch_content and selected:
        http = http or Http()
        pending = [item for item in selected if not item.has_content]
        if pending:
            with ThreadPoolExecutor(max_workers=4) as pool:
                for item, text, error in pool.map(lambda i: _fetch_one(i, http), pending):
                    if text:
                        storage.write_content(item.source_id, item.item_id, text)
                        item.has_content = True
                        content_ok += 1
                    else:
                        item.content_error = error
                        content_failed += 1

    contributing = sorted({item.source_id for item in on_date})
    enabled_ids = (
        sorted(source.id for source in sources if source.enabled) if sources else contributing
    )
    silent_sources = [source_id for source_id in enabled_ids if source_id not in contributing]

    sections_payload: list[dict[str, Any]] = []
    for section in profile.sections:
        bucket = [item for item in selected if item.section == section.id]
        bucket.sort(key=lambda item: item.extra["_score"], reverse=True)
        if not bucket:
            continue
        sections_payload.append(
            {
                "id": section.id,
                "title": section.title,
                "weight": section.weight,
                "items": [
                    {
                        **item.to_dict(),
                        "also_seen": item.also_seen,
                        "content_error": item.content_error,
                        "rank_score": item.extra.get("_score"),
                        "content_preview": (
                            (storage.read_content(item.source_id, item.item_id) or "")[
                                :CONTENT_PREVIEW_CHARS
                            ]
                            or None
                        ),
                    }
                    for item in bucket
                ],
            }
        )

    counts = {
        "candidates_on_date": len(on_date),
        "undated_assigned_to_ingest_date": len(undated),
        "excluded_already_emitted": excluded_emitted,
        "excluded_avoid_list": len(avoided),
        "collapsed_duplicates": collapsed_count,
        "dropped_for_source_cap": dropped_for_source_cap,
        "dropped_for_total_cap": dropped_for_cap,
        "selected": len(selected),
        "content_fetched_ok": content_ok,
        "content_fetch_failed": content_failed,
    }

    payload = {
        "date": on.isoformat(),
        "generated_at": iso(now),
        "profile": {"issue_title": profile.issue_title, "register": profile.register},
        "counts": counts,
        "sections": sections_payload,
        "avoided": [
            {"title": item.title, "source_id": item.source_id, "keyword": keyword}
            for item, keyword in avoided
        ],
        "silent_sources": silent_sources,
        "failed_sources_last_run": _latest_run_failures(storage),
    }

    markdown = _render_markdown(payload)
    md_path, json_path = storage.write_digest(on, markdown, payload)

    storage.append_emitted(
        on,
        [
            {
                "normalized_url": item.normalized_url,
                "item_id": item.item_id,
                "source_id": item.source_id,
                "section": item.section,
            }
            for item in selected
        ],
    )

    return {
        "date": on.isoformat(),
        "markdown_path": str(md_path),
        "json_path": str(json_path),
        "counts": counts,
        "sections": [
            {"title": section["title"], "items": len(section["items"])}
            for section in sections_payload
        ],
        "silent_sources": silent_sources,
        "failed_sources": payload["failed_sources_last_run"],
    }


def _render_markdown(payload: dict[str, Any]) -> str:
    counts = payload["counts"]
    lines: list[str] = [
        f"# {payload['profile']['issue_title']} — skeleton for {payload['date']}",
        "",
        f"Generated {payload['generated_at']} by `mf digest`. Machine output, no opinions.",
        f"The human issue belongs at `editorial/{payload['date']}-morning-feed.md`.",
        "",
        "## Funnel",
        "",
        f"- candidates on this date: {counts['candidates_on_date']}",
        f"- undated items filed under their ingest date: "
        f"{counts['undated_assigned_to_ingest_date']}",
        f"- excluded (already used in an earlier issue): {counts['excluded_already_emitted']}",
        f"- excluded (avoid list): {counts['excluded_avoid_list']}",
        f"- collapsed duplicates: {counts['collapsed_duplicates']}",
        f"- dropped for the per-source cap: {counts['dropped_for_source_cap']}",
        f"- dropped for the total cap: {counts['dropped_for_total_cap']}",
        f"- **selected: {counts['selected']}**",
        f"- content fetched: {counts['content_fetched_ok']} ok / "
        f"{counts['content_fetch_failed']} failed",
        "",
    ]

    for section in payload["sections"]:
        lines.append(
            f"## {section['title']} — weight {section['weight']} — {len(section['items'])} items"
        )
        lines.append("")
        for index, item in enumerate(section["items"], start=1):
            lines.append(f"### {index}. {item['title']}")
            lines.append(f"- url: {item['url']}")
            meta = [f"source: `{item['source_id']}` ({item['source_name']})"]
            if item.get("published_at"):
                meta.append(f"published {item['published_at']}")
            if item.get("score") is not None:
                meta.append(f"score {item['score']}")
            meta.append(f"rank {item.get('rank_score')}")
            lines.append("- " + " · ".join(meta))
            if item.get("also_seen"):
                lines.append(f"- also seen on: {', '.join(item['also_seen'])}")
            if item.get("summary"):
                lines.append(f"- summary: {item['summary']}")
            else:
                lines.append("- summary: (feed gave us nothing; rely on content or say so)")
            if item.get("content_preview"):
                preview = item["content_preview"].replace("\n", " ")
                lines.append(f"- content: {preview}")
            if item.get("content_error"):
                lines.append(f"- content_error: {item['content_error']}")
            lines.append("")

    if payload["avoided"]:
        lines.append("## Dropped by the avoid list")
        lines.append("")
        for entry in payload["avoided"]:
            lines.append(
                f"- {entry['title']} — `{entry['source_id']}` (matched '{entry['keyword']}')"
            )
        lines.append("")

    if payload["silent_sources"]:
        lines.append("## Sources with nothing on this date")
        lines.append("")
        lines.append("- " + ", ".join(payload["silent_sources"]))
        lines.append("")

    if payload["failed_sources_last_run"]:
        lines.append("## Sources that failed on the last ingest")
        lines.append("")
        for failure in payload["failed_sources_last_run"]:
            lines.append(f"- {failure}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
