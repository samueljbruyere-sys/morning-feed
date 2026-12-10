"""`mf` — the command line. Tries to be helpful, occasionally tries to be funny."""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any

from . import __version__
from .adapters import FetchContext, get_adapter
from .config import (
    data_dir,
    editorial_dir,
    load_dotenv,
    load_profile,
    load_sources,
    project_root,
    validate_sources_against_profile,
)
from .digest import build_digest
from .errors import MorningFeedError
from .http import Http
from .humour import quip
from .ingest import ingest_all
from .models import Source
from .queries import query_by_date, query_by_keyword, query_by_source
from .storage import Storage
from .time_utils import utc_now


def _print(message: str = "") -> None:
    print(message)


def _say(kind: str) -> None:
    line = quip(kind)
    if line:
        _print(line)


def _parse_date(value: str | None, flag: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise MorningFeedError(f"{flag} expects YYYY-MM-DD, got {value!r}") from exc


def _records_json(storage: Storage, items) -> list[dict[str, Any]]:
    payload = []
    for item in items:
        data = item.to_dict()
        data["has_content"] = item.has_content
        payload.append(data)
    return payload


def _print_records(items) -> None:
    if not items:
        _print("  (nothing)")
        return
    for item in items:
        marker = "* " if item.has_content else "  "
        day = item.effective_date
        day_text = day.isoformat() if day else "?"
        _print(f"{marker}{day_text} | {item.source_id} | {item.title}")
        _print(f"  {item.url}")


# --------------------------------------------------------------------- check
def _check_source(source: Source, ctx: FetchContext) -> dict[str, Any]:
    try:
        items = get_adapter(source.method)(source, ctx)
    except Exception as exc:  # this command exists to report failures, not to have them
        return {"source": source, "ok": False, "error": str(exc), "count": 0, "newest": None}
    newest = None
    for item in items:
        if item.published_at and (newest is None or item.published_at > newest):
            newest = item.published_at
    return {"source": source, "ok": True, "error": None, "count": len(items), "newest": newest}


def cmd_sources(args: argparse.Namespace, storage: Storage, sources: list[Source]) -> int:
    if not args.check:
        if args.json:
            _print(
                json.dumps(
                    [
                        {
                            "id": source.id,
                            "name": source.name,
                            "method": source.method,
                            "section": source.section,
                            "weight": source.weight,
                            "enabled": source.enabled,
                            "notes": source.notes,
                        }
                        for source in sources
                    ],
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
        for source in sources:
            suffix = "" if source.enabled else " [disabled]"
            _print(f"- {source.id} ({source.method}, {source.section}, w={source.weight}){suffix}")
            if source.notes:
                _print(f"    note: {source.notes}")
        return 0

    http = Http()
    ctx = FetchContext(http=http, run_id="check", now=utc_now())
    targets = sources if args.all else [source for source in sources if source.enabled]

    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for result in pool.map(lambda source: _check_source(source, ctx), targets):
            results.append(result)

    if args.json:
        _print(
            json.dumps(
                [
                    {
                        "id": result["source"].id,
                        "name": result["source"].name,
                        "method": result["source"].method,
                        "enabled": result["source"].enabled,
                        "ok": result["ok"],
                        "items": result["count"],
                        "newest": result["newest"],
                        "error": result["error"],
                    }
                    for result in results
                ],
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    failures = 0
    for result in results:
        source: Source = result["source"]
        label = f"- {source.id} ({source.method})"
        if result["ok"]:
            newest = result["newest"] or "no dates"
            _print(f"{label} — ok, {result['count']} items, newest {newest}")
        else:
            if source.enabled:
                failures += 1
            _print(f"{label} — FAILED: {result['error']}")
            if source.notes:
                _print(f"    note: {source.notes}")

    disabled = [source for source in sources if not source.enabled]
    if disabled and not args.all:
        _print("")
        _print(f"{len(disabled)} disabled source(s) not checked (use --all to include them):")
        for source in disabled:
            _print(f"  - {source.id}: {source.notes or 'no note'}")

    _print("")
    _print(f"checked {len(results)} source(s), {failures} enabled failure(s)")
    _say("check_ok" if failures == 0 else "check_partial")
    return 1 if failures else 0


# -------------------------------------------------------------------- ingest
def cmd_ingest(args: argparse.Namespace, storage: Storage, sources: list[Source]) -> int:
    http = Http()
    report = ingest_all(
        sources,
        storage,
        http,
        workers=args.workers,
        force=args.force,
        only=args.source,
    )
    payload = report.to_dict()
    totals = payload["totals"]

    for result in payload["results"]:
        if result["skipped"]:
            _print(f"- {result['source_id']}: skipped ({result['skipped']})")
        elif result["ok"]:
            _print(
                f"- {result['source_id']}: ok, {result['fetched']} fetched, "
                f"{result['new']} new, {result['updated']} seen again"
            )
        else:
            _print(f"- {result['source_id']}: FAILED — {result['error']}")

    _print("")
    _print(
        f"run {payload['run_id']}: {totals['ok']} ok, {totals['failed']} failed, "
        f"{totals['skipped']} skipped, {totals['new']} new items"
    )
    if totals["new"] == 0:
        _say("ingest_empty")
    elif totals["failed"]:
        _say("ingest_partial")
    else:
        _say("ingest_ok")
    return 0


# --------------------------------------------------------------------- query
def cmd_query(args: argparse.Namespace, storage: Storage) -> int:
    if args.query_command == "source":
        items = query_by_source(storage, args.source_id, limit=args.limit)
    elif args.query_command == "keyword":
        items = query_by_keyword(storage, args.keyword, source_id=args.source, limit=args.limit)
    else:
        on = _parse_date(args.on, "--on")
        start = _parse_date(args.start, "--from")
        end = _parse_date(args.end, "--to")
        if not any([on, start, end]):
            raise MorningFeedError("query archive needs --on, or --from/--to")
        items = query_by_date(
            storage, on=on, start=start, end=end, source_id=args.source, limit=args.limit
        )

    if args.json:
        _print(json.dumps(_records_json(storage, items), ensure_ascii=False, indent=2))
    else:
        _print_records(items)
        _print("")
        _print(f"{len(items)} item(s)")
    return 0


def cmd_read(args: argparse.Namespace, storage: Storage) -> int:
    item = storage.load_item(args.source_id, args.item_id)
    if item is None:
        _print(f"no such item: {args.source_id}/{args.item_id}", file=sys.stderr)
        return 2
    content = storage.read_content(args.source_id, args.item_id)
    if args.json:
        payload = item.to_dict()
        payload["content"] = content
        _print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    _print(f"# {item.title}")
    _print(f"{item.url}")
    _print(f"source: {item.source_id} ({item.source_name}) · published {item.published_at}")
    if item.summary:
        _print("")
        _print(item.summary)
    if content:
        _print("")
        _print("--- stored content ---")
        _print(content)
    else:
        _print("")
        _print("(no stored content for this item)")
    return 0


# -------------------------------------------------------------------- digest
def cmd_digest(args: argparse.Namespace, storage: Storage, sources: list[Source]) -> int:
    profile = load_profile()
    on = _parse_date(args.on, "--on") or utc_now().date()
    result = build_digest(
        storage,
        profile,
        on,
        sources=sources,
        top=args.top,
        fetch_content=not args.no_fetch_content,
    )
    if args.json:
        _print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    counts = result["counts"]
    _print(f"digest for {result['date']}")
    _print(
        f"  candidates {counts['candidates_on_date']} → selected {counts['selected']} "
        f"(collapsed {counts['collapsed_duplicates']}, avoid {counts['excluded_avoid_list']}, "
        f"already emitted {counts['excluded_already_emitted']})"
    )
    _print(
        f"  content: {counts['content_fetched_ok']} fetched, "
        f"{counts['content_fetch_failed']} failed"
    )
    for section in result["sections"]:
        _print(f"  - {section['title']}: {section['items']} item(s)")
    if result["silent_sources"]:
        _print(f"  silent sources: {', '.join(result['silent_sources'])}")
    if result["failed_sources"]:
        _print("  failed on last ingest:")
        for failure in result["failed_sources"]:
            _print(f"    - {failure}")
    _print("")
    _print(f"skeleton: {result['markdown_path']}")
    _print(f"json:     {result['json_path']}")
    _print(f"issue goes here: {editorial_dir()}/{result['date']}-morning-feed.md")
    _print("")
    _say("digest" if counts["selected"] else "digest_empty")
    return 0


# --------------------------------------------------------------------- stats
def cmd_stats(args: argparse.Namespace, storage: Storage, sources: list[Source]) -> int:
    items = storage.load_items()
    by_source: dict[str, int] = {}
    by_section: dict[str, int] = {}
    with_content = 0
    for item in items:
        by_source[item.source_id] = by_source.get(item.source_id, 0) + 1
        by_section[item.section] = by_section.get(item.section, 0) + 1
        with_content += 1 if item.has_content else 0
    coverage = storage.date_coverage()
    payload = {
        "items_total": len(items),
        "items_with_content": with_content,
        "sources_configured": len(sources),
        "sources_enabled": sum(1 for source in sources if source.enabled),
        "sources_with_data": len(by_source),
        "by_source": dict(sorted(by_source.items(), key=lambda pair: -pair[1])),
        "by_section": dict(sorted(by_section.items(), key=lambda pair: -pair[1])),
        "date_coverage": coverage,
    }
    if args.json:
        _print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    _print(f"items: {payload['items_total']} ({with_content} with stored content)")
    _print(
        f"sources: {payload['sources_enabled']} enabled of {payload['sources_configured']} "
        f"configured, {payload['sources_with_data']} with data"
    )
    _print("")
    _print("by section:")
    for section, count in payload["by_section"].items():
        _print(f"  - {section}: {count}")
    _print("")
    _print("by source:")
    for source_id, count in payload["by_source"].items():
        _print(f"  - {source_id}: {count}")
    _print("")
    _print("date coverage:")
    for day, count in coverage.items():
        _print(f"  - {day}: {count}")
    return 0


def cmd_render(args: argparse.Namespace, storage: Storage) -> int:
    from .render import render_digest

    on = _parse_date(args.on, "--on") or utc_now().date()
    folder = "briefs" if args.brief else "digests"
    digest_path = storage.data_root / folder / f"{on.isoformat()}.json"
    if not digest_path.exists():
        needed = (
            f"mf brief --on {on.isoformat()}" if args.brief else f"mf digest --on {on.isoformat()}"
        )
        raise MorningFeedError(f"no {folder[:-1]} for {on.isoformat()}; run: {needed}")

    payload = json.loads(digest_path.read_text(encoding="utf-8"))
    out_dir = Path(args.out) if args.out else (project_root() / "viewer")
    result = render_digest(payload, out_dir, prefix="brief" if args.brief else "feed")

    if args.json:
        _print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    stats = result["stats"]
    _print(f"rendered {result['date']}")
    _print(f"  program: {result['program_path']}")
    _print(f"  page:    {result['html_path']}")
    _print(
        f"  {stats['statements']} statements, {stats['buttons']} buttons, "
        f"{stats['open_url']} links, {stats['to_assistant']} feedback actions"
    )
    if stats["duplicate_names"]:
        _print(f"  warning: {stats['duplicate_names']} duplicate statement names")
    if result["missing_bundle_files"]:
        _print("")
        _print("  the OpenUI bundle is not vendored yet, so the page will show a notice:")
        for name in result["missing_bundle_files"]:
            _print(f"    missing {out_dir / name}")
        _print("    fix: scripts/setup-viewer.sh")
    _print("")
    _say("render")
    return 0


def cmd_brief(args: argparse.Namespace, storage: Storage) -> int:
    from .brief import brief_skeleton, build_brief, load_client_profile
    from .crumbs import load_concepts, load_crumbs

    on = _parse_date(args.on, "--on") or utc_now().date()
    digest_path = storage.digests_root / f"{on.isoformat()}.json"
    if not digest_path.exists():
        raise MorningFeedError(
            f"no digest for {on.isoformat()}; run: mf digest --on {on.isoformat()}"
        )

    profile_path = (
        Path(args.profile) if args.profile else (project_root() / "config" / "client-profile.yaml")
    )
    profile = load_client_profile(profile_path)
    crumbs = load_crumbs(project_root() / "config" / "crumbs.yaml")
    concepts = load_concepts(project_root() / "config" / "agent-concepts.yaml")
    digest = json.loads(digest_path.read_text(encoding="utf-8"))

    payload = build_brief(digest, profile, crumbs, concepts, on)

    briefs_dir = storage.data_root / "briefs"
    briefs_dir.mkdir(parents=True, exist_ok=True)
    json_path = briefs_dir / f"{on.isoformat()}.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    issue_dir = project_root() / "editorial" / "client"
    issue_dir.mkdir(parents=True, exist_ok=True)
    skeleton_path = issue_dir / f"{on.isoformat()}-brief.md"
    skeleton_path.write_text(brief_skeleton(payload, profile), encoding="utf-8")

    if args.json:
        _print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    counts = payload["counts"]
    _print(f"client brief for {on.isoformat()}")
    _print(
        f"  {counts['sources_checked']} sources checked → {counts['selected']} item(s) "
        f"for him (cap {profile.max_items})"
    )
    _print(f"  sections: {', '.join(s['title'] for s in payload['sections']) or '(none)'}")
    if payload.get("crumb"):
        _print(
            f"  crumb (editor only, level {payload['crumb']['level']}): "
            f"{payload['crumb']['id']} — never rendered, never printed"
        )
    if payload.get("unknowns"):
        _print(f"  still unknown, therefore off: {', '.join(payload['unknowns'])}")
    _print("")
    _print(f"skeleton: {skeleton_path}")
    _print(f"payload:  {json_path}")
    _print(f"page:     .venv/bin/mf render --on {on.isoformat()} --brief")
    _print("")
    _say("digest")
    return 0


# ---------------------------------------------------------------------- main
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mf",
        description="morning-feed: harvest feeds locally, digest them daily.",
    )
    parser.add_argument("--version", action="version", version=f"morning-feed {__version__}")
    parser.add_argument(
        "--serious",
        action="store_true",
        help="disable the jokes (also: MF_SERIOUS=1)",
    )
    parser.add_argument("--data", help="override the data directory (default: ./data)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest = subparsers.add_parser("ingest", help="fetch enabled sources into data/")
    ingest.add_argument("--source", help="ingest a single source id")
    ingest.add_argument("--force", action="store_true", help="ignore the fetch cache")
    ingest.add_argument("--workers", type=int, default=8)

    sources_parser = subparsers.add_parser("sources", help="list or validate sources")
    sources_parser.add_argument("--check", action="store_true", help="fetch each source live")
    sources_parser.add_argument("--all", action="store_true", help="include disabled sources")
    sources_parser.add_argument("--json", action="store_true")

    query = subparsers.add_parser("query", help="query stored items")
    query_sub = query.add_subparsers(dest="query_command", required=True)

    query_source = query_sub.add_parser("source", help="items from one source")
    query_source.add_argument("source_id")
    query_source.add_argument("--limit", type=int)
    query_source.add_argument("--json", action="store_true")

    query_keyword = query_sub.add_parser("keyword", help="search titles and summaries")
    query_keyword.add_argument("keyword")
    query_keyword.add_argument("--source")
    query_keyword.add_argument("--limit", type=int)
    query_keyword.add_argument("--json", action="store_true")

    query_archive = query_sub.add_parser("archive", help="items by date")
    query_archive.add_argument("--on")
    query_archive.add_argument("--from", dest="start")
    query_archive.add_argument("--to", dest="end")
    query_archive.add_argument("--source")
    query_archive.add_argument("--limit", type=int)
    query_archive.add_argument("--json", action="store_true")

    read = subparsers.add_parser("read", help="show one stored item")
    read.add_argument("source_id")
    read.add_argument("item_id")
    read.add_argument("--json", action="store_true")

    digest = subparsers.add_parser("digest", help="build the digest skeleton for a date")
    digest.add_argument("--on", help="date to digest (default: today, UTC)")
    digest.add_argument("--top", type=int, help="override profile max_total")
    digest.add_argument(
        "--no-fetch-content", action="store_true", help="skip fetching article text"
    )
    digest.add_argument("--json", action="store_true")

    stats = subparsers.add_parser("stats", help="what is actually in the store")
    stats.add_argument("--json", action="store_true")

    render = subparsers.add_parser("render", help="render a digest as a static HTML page")
    render.add_argument("--on", help="date to render (default: today, UTC)")
    render.add_argument("--out", help="output directory (default: ./viewer)")
    render.add_argument(
        "--brief", action="store_true", help="render the client brief instead of the digest"
    )
    render.add_argument("--json", action="store_true")

    brief = subparsers.add_parser("brief", help="build the client brief from a digest")
    brief.add_argument("--on", help="date to build (default: today, UTC)")
    brief.add_argument("--profile", help="client profile (default: config/client-profile.yaml)")
    brief.add_argument("--json", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.serious:
        import os

        os.environ["MF_SERIOUS"] = "1"

    load_dotenv()

    try:
        sources = load_sources()
        profile = load_profile()
        warnings = validate_sources_against_profile(sources, profile)
        for warning in warnings:
            _print(f"warning: {warning}", file=sys.stderr)

        storage = Storage(Path(args.data) if args.data else data_dir())

        if args.command == "ingest":
            return cmd_ingest(args, storage, sources)
        if args.command == "sources":
            return cmd_sources(args, storage, sources)
        if args.command == "query":
            return cmd_query(args, storage)
        if args.command == "read":
            return cmd_read(args, storage)
        if args.command == "digest":
            return cmd_digest(args, storage, sources)
        if args.command == "stats":
            return cmd_stats(args, storage, sources)
        if args.command == "render":
            return cmd_render(args, storage)
        if args.command == "brief":
            return cmd_brief(args, storage)
    except MorningFeedError as exc:
        _print(f"error: {exc}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
