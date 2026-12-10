"""Turn a digest payload into an OpenUI Lang program.

No model is involved. The digest is already structured, so the UI is generated
deterministically from it: same input, same program, every time. A model would
only add latency, tokens and the chance of inventing a headline.

The program targets OpenUI's `openuiChatLibrary` (root component `Card`) and
deliberately avoids `Card.sources`, which fetches favicons from
`google.com/s2/favicons` — a third-party request on every page view.
"""

from __future__ import annotations

import re
from typing import Any

MAX_SUMMARY_CHARS = 420
MAX_TITLE_CHARS = 200


def q(text: str | None) -> str:
    """Quote a string for OpenUI Lang.

    Rather than rely on escape sequences (which the language spec does not
    document), we normalise the text so no escaping is needed: whitespace
    collapses to single spaces, straight quotes become typographic ones, and
    backslashes and control characters are dropped.
    """
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    value = value.replace("\\", "")
    value = value.replace('"', "\u201d").replace("'", "\u2019")
    value = "".join(char for char in value if char.isprintable())
    return f'"{value}"'


def _truncate(text: str | None, limit: int) -> str:
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    # Feed summaries often carry Markdown headings ("### Highlights"). Rendered
    # as markdown they become surprise headings inside a card, so drop the
    # markers and keep the words.
    value = re.sub(r"(^|\s)#{1,6}\s+", r"\1", value)
    if len(value) <= limit:
        return value
    return value[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def _item_meta(item: dict[str, Any]) -> str:
    parts = [str(item.get("source_name") or item.get("source_id") or "unknown source")]
    published = str(item.get("published_at") or "")
    if published:
        parts.append(published[:16].replace("T", " ") + " UTC")
    score = item.get("score")
    if isinstance(score, (int, float)) and score:
        parts.append(f"score {int(score)}")
    also_seen = item.get("also_seen") or []
    if also_seen:
        parts.append("also on " + ", ".join(str(source) for source in also_seen))
    return " · ".join(parts)


def digest_to_openui(payload: dict[str, Any], *, max_summary: int = MAX_SUMMARY_CHARS) -> str:
    """Return a complete OpenUI Lang program for one digest payload."""
    date = str(payload.get("date") or "")
    profile = payload.get("profile") or {}
    counts = payload.get("counts") or {}
    sections = payload.get("sections") or []

    statements: list[str] = []
    root_refs: list[str] = []

    def add(name: str, expression: str) -> str:
        statements.append(f"{name} = {expression}")
        return name

    plain = str(profile.get("register") or "") == "plain_english"

    title = f"{profile.get('issue_title') or 'Morning Feed'} — {date}"
    if plain:
        subtitle = f"{counts.get('selected', 0)} things worth a look"
    else:
        subtitle = (
            f"{counts.get('selected', 0)} items · "
            f"{counts.get('candidates_on_date', 0)} candidates · "
            f"{profile.get('register', 'technical')} register"
        )
    root_refs.append(add("header", f"CardHeader({q(title)}, {q(subtitle)})"))

    if not plain:
        lede = (
            f"**{counts.get('candidates_on_date', 0)} candidates → "
            f"{counts.get('selected', 0)} selected.** "
            f"{counts.get('collapsed_duplicates', 0)} duplicates collapsed · "
            f"{counts.get('dropped_for_source_cap', 0)} dropped by the per-source cap · "
            f"{counts.get('dropped_for_total_cap', 0)} by the total cap · "
            f"{counts.get('excluded_avoid_list', 0)} by the avoid list."
        )
        root_refs.append(add("lede", f"TextContent({q(lede)})"))

    # Boxes are the explicit half: "what I did today", "one thing to know".
    # The payload may also carry a `crumb`, which is editor-only and is
    # deliberately never rendered here.
    for index, box in enumerate(payload.get("boxes") or []):
        body = str(box.get("body") or "").strip()
        if not body:
            continue
        title = box.get("title")
        if title:
            root_refs.append(add(f"box{index}_head", f"InlineHeader({q(title)})"))
        root_refs.append(add(f"box{index}_body", f"TextContent({q(body)})"))

    for section_index, section in enumerate(sections):
        items = section.get("items") or []
        section_title = str(section.get("title") or section.get("id") or "Section")
        count_label = (
            ("1 thing" if len(items) == 1 else f"{len(items)} things")
            if plain
            else f"{len(items)} item(s)"
        )
        root_refs.append(
            add(f"s{section_index}_head", f"InlineHeader({q(section_title)}, {q(count_label)})")
        )

        for item_index, item in enumerate(items):
            prefix = f"s{section_index}_i{item_index}"
            item_title = _truncate(item.get("title"), MAX_TITLE_CHARS)
            body = _truncate(item.get("summary") or item.get("content_preview"), max_summary)
            if not body:
                body = "Headline only — no summary in the feed and no stored content."

            root_refs.append(
                add(f"{prefix}_head", f"InlineHeader({q(item_title)}, {q(_item_meta(item))})")
            )
            root_refs.append(add(f"{prefix}_body", f"TextContent({q(body)})"))

            read = add(
                f"{prefix}_read",
                f"Button({q('Read')}, @OpenUrl({q(item.get('url'))}), "
                f'"secondary", "normal", "small")',
            )
            more = add(
                f"{prefix}_more",
                f"Button({q('More like this')}, "
                f"@ToAssistant({q('more like this: ' + item_title)}), "
                f'"tertiary", "normal", "small")',
            )
            less = add(
                f"{prefix}_less",
                f"Button({q('Less like this')}, "
                f"@ToAssistant({q('less like this: ' + item_title)}), "
                f'"tertiary", "normal", "small")',
            )
            root_refs.append(add(f"{prefix}_btns", f"Buttons([{read}, {more}, {less}], \"row\")"))
            root_refs.append(add(f"{prefix}_sep", "Separator()"))

    housekeeping = (
        f"Content fetched for {counts.get('content_fetched_ok', 0)} items "
        f"({counts.get('content_fetch_failed', 0)} failed). "
        f"{counts.get('undated_assigned_to_ingest_date', 0)} undated items filed under the "
        "ingest date. Feedback buttons log locally; nothing leaves this machine."
    )
    root_refs.append(add("footer", f"Callout(\"neutral\", {q('Housekeeping')}, {q(housekeeping)})"))

    silent = payload.get("silent_sources") or []
    if silent:
        tags = ", ".join(q(str(source)) for source in silent[:24])
        root_refs.append(
            add("silent_head", f"InlineHeader({q('Silent sources')}, {q(f'{len(silent)} today')})")
        )
        root_refs.append(add("silent_tags", f"TagBlock([{tags}], \"sm\")"))

    root = f"root = Card([{', '.join(root_refs)}])"
    return "\n".join([root, *statements]) + "\n"


def program_stats(program: str) -> dict[str, int]:
    """Cheap structural sanity checks without a parser."""
    lines = [line for line in program.splitlines() if line.strip()]
    names = [line.split("=", 1)[0].strip() for line in lines if "=" in line]
    return {
        "statements": len(lines),
        "unique_names": len(set(names)),
        "duplicate_names": len(names) - len(set(names)),
        "has_root": int(any(name == "root" for name in names)),
        "buttons": program.count("Button("),
        "open_url": program.count("@OpenUrl("),
        "to_assistant": program.count("@ToAssistant("),
    }
