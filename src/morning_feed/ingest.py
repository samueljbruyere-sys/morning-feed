"""Ingest: fetch every enabled source, keep the failures to ourselves (mostly)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .adapters import FetchContext, get_adapter
from .errors import FetchError
from .http import Http
from .models import Item, Source
from .storage import Storage
from .time_utils import iso, run_id, utc_now


@dataclass
class SourceResult:
    source_id: str
    ok: bool
    fetched: int = 0
    new: int = 0
    updated: int = 0
    error: str | None = None
    skipped: str | None = None
    duration_s: float = 0.0


@dataclass
class IngestReport:
    run: str
    started_at: str
    finished_at: str
    results: list[SourceResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        ok = [result for result in self.results if result.ok]
        failed = [result for result in self.results if not result.ok and not result.skipped]
        skipped = [result for result in self.results if result.skipped]
        return {
            "run_id": self.run,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "totals": {
                "sources": len(self.results),
                "ok": len(ok),
                "failed": len(failed),
                "skipped": len(skipped),
                "fetched": sum(result.fetched for result in self.results),
                "new": sum(result.new for result in self.results),
                "updated": sum(result.updated for result in self.results),
            },
            "results": [asdict(result) for result in self.results],
        }


def _fetch(source: Source, ctx: FetchContext) -> list[Item]:
    return get_adapter(source.method)(source, ctx)


def ingest_all(
    sources: list[Source],
    storage: Storage,
    http: Http,
    *,
    now: datetime | None = None,
    workers: int = 8,
    force: bool = False,
    min_interval_minutes: int = 30,
    only: str | None = None,
) -> IngestReport:
    """Fetch sources concurrently, write sequentially, never let one bad feed
    take the whole morning down."""
    now = now or utc_now()
    run = run_id(now)
    now_iso = iso(now)
    ctx = FetchContext(http=http, run_id=run, now=now)

    selected = [source for source in sources if source.enabled]
    if only:
        selected = [source for source in sources if source.id == only]
        if not selected:
            raise FetchError(f"unknown source: {only}")

    to_fetch: list[Source] = []
    results: dict[str, SourceResult] = {}
    for source in selected:
        if not force:
            last = storage.last_fetch(source.id)
            if last and now - last < timedelta(minutes=min_interval_minutes):
                minutes = int((now - last).total_seconds() // 60)
                results[source.id] = SourceResult(
                    source_id=source.id,
                    ok=True,
                    skipped=f"fetched {minutes}m ago (use --force to refetch)",
                )
                continue
        to_fetch.append(source)

    fetched: dict[str, list[Item]] = {}
    errors: dict[str, str] = {}
    if to_fetch:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = {pool.submit(_fetch, source, ctx): source for source in to_fetch}
            for future, source in futures.items():
                started = utc_now()
                try:
                    fetched[source.id] = future.result()
                except FetchError as exc:
                    errors[source.id] = str(exc)
                except Exception as exc:  # adapters are third-party-ish; contain the blast radius
                    errors[source.id] = f"{type(exc).__name__}: {exc}"
                finally:
                    results.setdefault(
                        source.id,
                        SourceResult(
                            source_id=source.id,
                            ok=False,
                            duration_s=round((utc_now() - started).total_seconds(), 2),
                        ),
                    )

    for source in to_fetch:
        result = results[source.id]
        if source.id in errors:
            result.ok = False
            result.error = errors[source.id]
            continue
        items = fetched.get(source.id, [])
        entries: list[dict[str, Any]] = []
        try:
            for item in items:
                is_new, meta = storage.write_item(source, item, now_iso)
                result.new += 1 if is_new else 0
                result.updated += 0 if is_new else 1
                entries.append(
                    {
                        "item_id": meta["item_id"],
                        "url": meta["url"],
                        "title": meta["title"],
                        "published_at": meta.get("published_at"),
                        "score": meta.get("score"),
                    }
                )
            storage.write_snapshot(source.id, now.date(), run, entries)
            storage.record_fetch(source.id, run, now_iso)
            result.fetched = len(items)
            result.ok = True
        except Exception as exc:  # storage problems are per-source too
            result.ok = False
            result.error = f"storage error: {type(exc).__name__}: {exc}"

    ordered = [results[source.id] for source in selected if source.id in results]
    report = IngestReport(
        run=run,
        started_at=now_iso,
        finished_at=iso(utc_now()),
        results=ordered,
    )
    storage.write_run(report.to_dict())
    return report
