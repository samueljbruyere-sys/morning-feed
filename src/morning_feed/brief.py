"""The client brief: the same harvest, rebuilt for someone who asked a question.

His ask was "what are these AI agents and how do I use them?", so the brief is
explicit about what it did and teaches one idea a day. Everything else stays
implicit: one crumb, unlabelled, handed to the editor and never rendered.

Nothing here decides anything about him. The profile says `unknown` wherever a
question has not been asked, and unknown means off.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from .crumbs import Concept, Crumb, eligible_crumbs, pick_for_date
from .errors import ConfigError

UNKNOWN = "unknown"
NO_GUILT_LINES = (
    "Nothing here is compulsory. Skip a day, skip a week — it will still be here.",
    "This is a diversion, not homework. Read one item and close it.",
    "If today is busy, the brief will keep. It is not keeping score.",
)


@dataclass(frozen=True)
class ClientProfile:
    client_name: str
    issue_title: str
    register: str
    length: str
    max_items: int
    sections: tuple[str, ...]
    local_radar: str
    arabic: str
    voice: str
    humour: str
    boundaries: tuple[str, ...]
    interests: tuple[str, ...]
    teach_explicitly: bool
    crumbs: bool
    crumb_level: int
    unknowns: tuple[str, ...] = field(default_factory=tuple)

    def is_known(self, field_name: str) -> bool:
        return field_name not in self.unknowns


def _is_unknown(value: Any) -> bool:
    return isinstance(value, str) and value.strip().lower() == UNKNOWN


def load_client_profile(path: Path) -> ClientProfile:
    if not path.exists():
        raise ConfigError(f"client profile not found: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path.name} is not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path.name} must contain a mapping at the top level")

    unknowns = tuple(
        key
        for key in ("client_name", "local_radar", "arabic", "voice")
        if _is_unknown(data.get(key))
    )

    sections = data.get("sections") or []
    if not isinstance(sections, list) or not sections:
        raise ConfigError(f"{path.name}: 'sections' must be a non-empty list")

    try:
        max_items = int(data.get("max_items", 8))
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{path.name}: 'max_items' must be an integer") from exc
    try:
        crumb_level = int(data.get("crumb_level", 1))
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{path.name}: 'crumb_level' must be an integer") from exc

    return ClientProfile(
        client_name=str(data.get("client_name") or UNKNOWN),
        issue_title=str(data.get("issue_title") or "Morning Brief"),
        register=str(data.get("register") or "plain_english"),
        length=str(data.get("length") or "short"),
        max_items=max_items,
        sections=tuple(str(section) for section in sections),
        local_radar=str(data.get("local_radar") or UNKNOWN),
        arabic=str(data.get("arabic") or UNKNOWN),
        voice=str(data.get("voice") or UNKNOWN),
        humour=str(data.get("humour") or "light"),
        boundaries=tuple(str(item) for item in (data.get("boundaries") or [])),
        interests=tuple(str(item) for item in (data.get("interests") or [])),
        teach_explicitly=bool(data.get("teach_explicitly", True)),
        crumbs=bool(data.get("crumbs", True)),
        crumb_level=crumb_level,
        unknowns=unknowns,
    )


def _plain(text: str | None, limit: int = 320) -> str:
    """Collapse a stored summary to one plain line; the editor rewrites anyway."""
    value = re.sub(r"\s+", " ", str(text or "")).strip()
    value = re.sub(r"(^|\s)#{1,6}\s+", r"\1", value)
    if len(value) > limit:
        value = value[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return value


def build_brief(
    digest: dict[str, Any],
    profile: ClientProfile,
    crumbs: list[Crumb],
    concepts: list[Concept],
    day: date,
) -> dict[str, Any]:
    """Build a render-compatible payload for one client brief."""
    counts = digest.get("counts") or {}
    all_sections = digest.get("sections") or []

    contributing = {
        str(item.get("source_id"))
        for section in all_sections
        for item in (section.get("items") or [])
        if item.get("source_id")
    }
    silent = list(digest.get("silent_sources") or [])
    failed = list(digest.get("failed_sources_last_run") or [])

    wanted = set(profile.sections)
    pools: dict[str, list[dict[str, Any]]] = {}
    titles: dict[str, Any] = {}
    for section_id in profile.sections:
        for section in all_sections:
            if str(section.get("id")) == section_id and section_id in wanted:
                pools[section_id] = list(section.get("items") or [])
                titles[section_id] = section.get("title")
                break

    # Round-robin across the sections he asked for, so the cap is shared
    # instead of being eaten by whichever section happens to come first.
    chosen: dict[str, list[dict[str, Any]]] = {section_id: [] for section_id in pools}
    selected = 0
    index = 0
    while selected < profile.max_items:
        progressed = False
        for section_id, pool in pools.items():
            if index >= len(pool):
                continue
            chosen[section_id].append(pool[index])
            selected += 1
            progressed = True
            if selected >= profile.max_items:
                break
        if not progressed:
            break
        index += 1

    kept_sections: list[dict[str, Any]] = []
    for section_id, items in chosen.items():
        if not items:
            continue
        trimmed = [
            {
                "item_id": item.get("item_id"),
                "source_id": item.get("source_id"),
                "source_name": item.get("source_name"),
                "title": item.get("title"),
                "url": item.get("url"),
                "published_at": item.get("published_at"),
                "summary": _plain(item.get("summary") or item.get("content_preview")),
                "score": item.get("score"),
                "also_seen": item.get("also_seen") or [],
            }
            for item in items
        ]
        kept_sections.append(
            {
                "id": section_id,
                "title": titles.get(section_id),
                "weight": None,
                "items": trimmed,
            }
        )

    did_today = (
        f"This morning I checked {len(contributing) + len(silent)} sources and kept "
        f"{selected} item(s) for you. "
        f"{counts.get('excluded_avoid_list', 0)} were dropped as off-topic and "
        f"{counts.get('collapsed_duplicates', 0)} duplicates were merged. "
        + (
            f"{len(failed)} source(s) did not answer, so I carried on without them."
            if failed
            else "Every source answered."
        )
    )

    boxes: list[dict[str, Any]] = [
        {"id": "did_today", "title": "What I did today", "body": did_today},
    ]

    concept = pick_for_date(concepts, day)
    if profile.teach_explicitly and concept is not None:
        boxes.append(
            {
                "id": "one_thing",
                "title": f"One thing to know: {concept.title}",
                "body": f"{concept.body}\n\nTry: {concept.try_ask}",
            }
        )

    boxes.append(
        {
            "id": "no_guilt",
            "title": None,
            "body": NO_GUILT_LINES[day.toordinal() % len(NO_GUILT_LINES)],
        }
    )

    crumb: dict[str, Any] | None = None
    if profile.crumbs:
        chosen = pick_for_date(eligible_crumbs(crumbs, max_level=profile.crumb_level), day)
        if chosen is not None:
            crumb = {
                "id": chosen.id,
                "level": chosen.level,
                "crumb": chosen.crumb,
                "concept": chosen.concept,
                "teaches": chosen.teaches,
                "explain_if_asked": chosen.explain,
                "spoiler_note": chosen.spoiler_note,
            }

    return {
        "date": digest.get("date"),
        "profile": {
            "issue_title": profile.issue_title,
            "register": profile.register,
            "client_name": profile.client_name,
        },
        "counts": {
            **counts,
            "selected": selected,
            "sources_checked": len(contributing) + len(silent),
        },
        "boxes": boxes,
        "sections": kept_sections,
        "crumb": crumb,
        "silent_sources": silent,
        "failed_sources_last_run": failed,
        "unknowns": list(profile.unknowns),
    }


def brief_skeleton(payload: dict[str, Any], profile: ClientProfile) -> str:
    """Markdown for the editor: material, rules, and the hidden crumb."""
    counts = payload.get("counts") or {}
    lines: list[str] = [
        f"# {profile.issue_title} — client brief skeleton for {payload.get('date')}",
        "",
        "Machine output. The issue itself is written by the `client-brief-editor` skill.",
        "",
        "## How to write this one",
        "",
        f"- Register: **{profile.register}**. Short sentences. Explain any jargon in one line.",
        f"- Length: **{profile.length}** — about two minutes. A diversion, not homework.",
        f"- Cap: **{profile.max_items} items**. Fewer is better than padded.",
        f"- Humour: **{profile.humour}**. Warm, never at a person's expense.",
        "- Never invent a fact. If an item has no summary, say what it is and link it.",
        "- No streaks, no guilt, no 'you have not read this'.",
    ]
    if payload.get("unknowns"):
        lines.append(
            f"- Still unknown, therefore off: {', '.join(payload['unknowns'])}. Do not guess them."
        )
    lines.extend(["", "## Boxes (use as written, or rephrase in his register)", ""])
    for box in payload.get("boxes") or []:
        title = box.get("title") or "(no title)"
        lines.append(f"### {title}")
        lines.append("")
        lines.append(str(box.get("body") or "").strip())
        lines.append("")

    crumb = payload.get("crumb")
    if crumb:
        lines.extend(
            [
                "## Crumb — editor only, never printed",
                "",
                f"- Weave this in **unlabelled**, once, into an ordinary sentence: "
                f"`{crumb['crumb']}`",
                f"- Level {crumb['level']}. Do not explain it. Do not ask about it.",
                "- Never inside a security, crime or local item. If there is no natural home, "
                "skip it.",
                f"- If he asks, and only then: {crumb['explain_if_asked']}",
                f"- It is meant to lead to: {crumb['teaches']}",
            ]
        )
        if crumb.get("spoiler_note"):
            lines.append(f"- Spoiler note: {crumb['spoiler_note']}")
        lines.append("")

    lines.extend(["## Items", ""])
    for section in payload.get("sections") or []:
        lines.append(f"### {section.get('title')} ({len(section.get('items') or [])})")
        lines.append("")
        for item in section.get("items") or []:
            lines.append(f"**{item.get('title')}**")
            meta = [str(item.get("source_name") or item.get("source_id") or "")]
            if item.get("published_at"):
                meta.append(str(item["published_at"])[:16].replace("T", " ") + " UTC")
            lines.append("- " + " · ".join(part for part in meta if part))
            lines.append(f"- url: {item.get('url')}")
            lines.append(f"- summary: {item.get('summary') or '(nothing in the feed)'}")
            lines.append("")

    lines.extend(
        [
            "## Funnel",
            "",
            f"- candidates: {counts.get('candidates_on_date', 0)}",
            f"- selected for him: {counts.get('selected', 0)}",
            f"- sources checked: {counts.get('sources_checked', 0)}",
            f"- silent sources: {len(payload.get('silent_sources') or [])}",
            f"- failed sources: {len(payload.get('failed_sources_last_run') or [])}",
            "",
        ]
    )
    return "\n".join(lines).rstrip() + "\n"
