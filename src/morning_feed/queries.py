"""Queries over the local store. Deliberately boring."""

from __future__ import annotations

from datetime import date

from .models import StoredItem
from .storage import Storage
from .time_utils import date_of


def query_by_source(storage: Storage, source_id: str, limit: int | None = None) -> list[StoredItem]:
    items = storage.load_items([source_id])
    return items[:limit] if limit else items


def query_by_keyword(
    storage: Storage, keyword: str, source_id: str | None = None, limit: int | None = None
) -> list[StoredItem]:
    needle = keyword.lower()
    matches = [
        item
        for item in storage.load_items([source_id] if source_id else None)
        if needle in item.title.lower() or needle in (item.summary or "").lower()
    ]
    return matches[:limit] if limit else matches


def query_by_date(
    storage: Storage,
    on: date | None = None,
    start: date | None = None,
    end: date | None = None,
    source_id: str | None = None,
    limit: int | None = None,
) -> list[StoredItem]:
    matches: list[StoredItem] = []
    for item in storage.load_items([source_id] if source_id else None):
        day = item.effective_date or date_of(item.first_seen)
        if day is None:
            continue
        if on and day != on:
            continue
        if start and day < start:
            continue
        if end and day > end:
            continue
        matches.append(item)
    return matches[:limit] if limit else matches
