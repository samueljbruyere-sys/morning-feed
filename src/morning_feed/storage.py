"""Flat-file storage. JSON + Markdown, no database, git-ignored.

Layout::

    data/
      runs/run-YYYYMMDD-HHMMSS.json        one report per ingest
      digests/<date>.md / .json            machine skeleton for the editor
      digests/emitted.jsonl                what previous issues already used
      sources/<source_id>/
        manifest.jsonl                     append-only log of items
        last_fetch.json                    fetch cache bookkeeping
        snapshots/<date>.json              what we captured that day
        items/<item_id>/meta.json          the item record
        items/<item_id>/content.md         extracted article text (optional)
"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

from .models import Item, Source, StoredItem
from .time_utils import date_of, parse_iso
from .urls import item_id_for, normalize_url


class Storage:
    def __init__(self, data_root: Path) -> None:
        self.data_root = Path(data_root)

    # ------------------------------------------------------------------ paths
    @property
    def sources_root(self) -> Path:
        return self.data_root / "sources"

    @property
    def runs_root(self) -> Path:
        return self.data_root / "runs"

    @property
    def digests_root(self) -> Path:
        return self.data_root / "digests"

    def source_dir(self, source_id: str) -> Path:
        return self.sources_root / source_id

    def item_dir(self, source_id: str, item_id: str) -> Path:
        return self.source_dir(source_id) / "items" / item_id

    def meta_path(self, source_id: str, item_id: str) -> Path:
        return self.item_dir(source_id, item_id) / "meta.json"

    def content_path(self, source_id: str, item_id: str) -> Path:
        return self.item_dir(source_id, item_id) / "content.md"

    def manifest_path(self, source_id: str) -> Path:
        return self.source_dir(source_id) / "manifest.jsonl"

    def snapshot_path(self, source_id: str, day: date) -> Path:
        return self.source_dir(source_id) / "snapshots" / f"{day.isoformat()}.json"

    def last_fetch_path(self, source_id: str) -> Path:
        return self.source_dir(source_id) / "last_fetch.json"

    @property
    def emitted_path(self) -> Path:
        return self.digests_root / "emitted.jsonl"

    # ------------------------------------------------------------------ writes
    def write_item(self, source: Source, item: Item, now_iso: str) -> tuple[bool, dict[str, Any]]:
        """Persist an item. Returns (is_new, meta)."""
        normalized = normalize_url(item.url)
        item_id = item_id_for(item.url)
        meta_path = self.meta_path(source.id, item_id)
        meta_path.parent.mkdir(parents=True, exist_ok=True)

        is_new = not meta_path.exists()
        if is_new:
            meta: dict[str, Any] = {
                "item_id": item_id,
                "source_id": source.id,
                "source_name": source.name,
                "section": source.section,
                "method": source.method,
                "source_weight": source.weight,
                "title": item.title,
                "url": item.url,
                "normalized_url": normalized,
                "published_at": item.published_at,
                "first_seen": now_iso,
                "last_seen": now_iso,
                "summary": item.summary,
                "author": item.author,
                "score": item.score,
                "extra": item.extra or {},
                "has_content": False,
                "routable": bool(source.options.get("routable", source.section == "general")),
            }
        else:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["last_seen"] = now_iso
            meta["source_weight"] = source.weight
            meta["section"] = source.section
            meta["routable"] = bool(source.options.get("routable", source.section == "general"))
            if item.score is not None:
                meta["score"] = item.score
            if item.summary and len(item.summary) > len(meta.get("summary") or ""):
                meta["summary"] = item.summary
            if item.published_at and not meta.get("published_at"):
                meta["published_at"] = item.published_at

        meta_path.write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

        if is_new:
            with self.manifest_path(source.id).open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(meta, ensure_ascii=False) + "\n")

        return is_new, meta

    def write_snapshot(
        self, source_id: str, day: date, run: str, entries: Iterable[dict[str, Any]]
    ) -> None:
        """Merge today's capture with whatever an earlier run already saw."""
        path = self.snapshot_path(source_id, day)
        path.parent.mkdir(parents=True, exist_ok=True)
        existing: dict[str, dict[str, Any]] = {}
        if path.exists():
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                existing = {entry["item_id"]: entry for entry in payload.get("items", [])}
            except (json.JSONDecodeError, KeyError, TypeError):
                existing = {}
        for entry in entries:
            existing[entry["item_id"]] = entry
        merged = sorted(
            existing.values(), key=lambda entry: (entry.get("published_at") or "", entry["item_id"])
        )
        path.write_text(
            json.dumps(
                {"date": day.isoformat(), "last_run": run, "items": merged},
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    def write_content(self, source_id: str, item_id: str, text: str) -> None:
        path = self.content_path(source_id, item_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        meta_path = self.meta_path(source_id, item_id)
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["has_content"] = True
            meta_path.write_text(
                json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )

    def record_fetch(self, source_id: str, run: str, now_iso: str) -> None:
        path = self.last_fetch_path(source_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"run": run, "at": now_iso}, indent=2) + "\n", encoding="utf-8")

    def last_fetch(self, source_id: str) -> datetime | None:
        path = self.last_fetch_path(source_id)
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None
        return parse_iso(payload.get("at"))

    def write_run(self, report: dict[str, Any]) -> Path:
        self.runs_root.mkdir(parents=True, exist_ok=True)
        path = self.runs_root / f"{report['run_id']}.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return path

    def write_digest(self, day: date, markdown: str, payload: dict[str, Any]) -> tuple[Path, Path]:
        self.digests_root.mkdir(parents=True, exist_ok=True)
        md_path = self.digests_root / f"{day.isoformat()}.md"
        json_path = self.digests_root / f"{day.isoformat()}.json"
        md_path.write_text(markdown, encoding="utf-8")
        json_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return md_path, json_path

    def load_emitted(self) -> set[str]:
        if not self.emitted_path.exists():
            return set()
        emitted: set[str] = set()
        for line in self.emitted_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            url = payload.get("normalized_url")
            if url:
                emitted.add(str(url))
        return emitted

    def append_emitted(self, day: date, entries: Iterable[dict[str, Any]]) -> None:
        self.digests_root.mkdir(parents=True, exist_ok=True)
        with self.emitted_path.open("a", encoding="utf-8") as handle:
            for entry in entries:
                handle.write(
                    json.dumps({"date": day.isoformat(), **entry}, ensure_ascii=False) + "\n"
                )

    # ------------------------------------------------------------------ reads
    def load_item(self, source_id: str, item_id: str) -> StoredItem | None:
        path = self.meta_path(source_id, item_id)
        if not path.exists():
            return None
        return self._to_stored(json.loads(path.read_text(encoding="utf-8")))

    def load_items(self, source_ids: Iterable[str] | None = None) -> list[StoredItem]:
        items: list[StoredItem] = []
        if not self.sources_root.exists():
            return items
        roots = (
            [self.source_dir(source_id) for source_id in source_ids]
            if source_ids is not None
            else sorted(self.sources_root.iterdir())
        )
        for root in roots:
            items_root = root / "items"
            if not items_root.is_dir():
                continue
            for meta_path in sorted(items_root.glob("*/meta.json")):
                try:
                    meta = json.loads(meta_path.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    continue
                items.append(self._to_stored(meta))
        items.sort(key=lambda item: item.published_at or item.first_seen or "", reverse=True)
        return items

    def read_content(self, source_id: str, item_id: str) -> str | None:
        path = self.content_path(source_id, item_id)
        if not path.exists():
            return None
        return path.read_text(encoding="utf-8")

    def known_source_ids(self) -> list[str]:
        if not self.sources_root.exists():
            return []
        return sorted(path.name for path in self.sources_root.iterdir() if path.is_dir())

    # ------------------------------------------------------------------ helpers
    def _to_stored(self, meta: dict[str, Any]) -> StoredItem:
        source_id = str(meta.get("source_id") or "")
        item_id = str(meta.get("item_id") or "")
        has_content = self.content_path(source_id, item_id).exists()
        return StoredItem(
            item_id=item_id,
            source_id=source_id,
            source_name=str(meta.get("source_name") or source_id),
            section=str(meta.get("section") or "general"),
            method=str(meta.get("method") or "rss"),
            source_weight=float(meta.get("source_weight") or 1.0),
            title=str(meta.get("title") or "(untitled)"),
            url=str(meta.get("url") or ""),
            normalized_url=str(
                meta.get("normalized_url") or normalize_url(str(meta.get("url") or ""))
            ),
            published_at=meta.get("published_at"),
            first_seen=str(meta.get("first_seen") or ""),
            last_seen=str(meta.get("last_seen") or ""),
            summary=meta.get("summary"),
            author=meta.get("author"),
            score=meta.get("score"),
            extra=meta.get("extra") or {},
            has_content=has_content,
            routable=bool(meta.get("routable", False)),
        )

    def date_coverage(self) -> dict[str, int]:
        """How many items per effective date. Handy for spotting ingest gaps."""
        coverage: dict[str, int] = {}
        for item in self.load_items():
            day = item.effective_date or date_of(item.first_seen)
            key = day.isoformat() if day else "unknown"
            coverage[key] = coverage.get(key, 0) + 1
        return dict(sorted(coverage.items()))
