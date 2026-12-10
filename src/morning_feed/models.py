"""Data shapes. Plain dataclasses, no ORM, no ceremony."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from .time_utils import date_of


@dataclass(frozen=True)
class Source:
    """One entry from config/sources.yaml."""

    id: str
    name: str
    method: str  # rss | hn_api | github_releases | github_search
    url: str
    section: str
    weight: float = 1.0
    enabled: bool = True
    notes: str | None = None
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Item:
    """A freshly fetched item, before storage has had an opinion about it."""

    source_id: str
    title: str
    url: str
    published_at: str | None = None  # ISO-8601 UTC
    summary: str | None = None
    author: str | None = None
    score: float | None = None  # HN points, GitHub stars, ...
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Section:
    id: str
    title: str
    weight: float
    max_items: int


@dataclass(frozen=True)
class Route:
    section: str
    keywords: tuple[str, ...]
    exclude: tuple[str, ...] = ()


@dataclass(frozen=True)
class Profile:
    issue_title: str
    register: str
    max_total: int
    sections: tuple[Section, ...]
    routes: tuple[Route, ...]
    avoid: tuple[str, ...]
    max_per_source: int = 2

    def section(self, section_id: str) -> Section | None:
        for section in self.sections:
            if section.id == section_id:
                return section
        return None


@dataclass
class StoredItem:
    """An item as it exists on disk. Mutable: the digest re-routes it."""

    item_id: str
    source_id: str
    source_name: str
    section: str
    method: str
    source_weight: float
    title: str
    url: str
    normalized_url: str
    published_at: str | None
    first_seen: str
    last_seen: str
    summary: str | None = None
    author: str | None = None
    score: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)
    has_content: bool = False
    routable: bool = False
    also_seen: list[str] = field(default_factory=list)
    content_error: str | None = None

    @property
    def effective_date(self) -> date | None:
        """Publication date if the feed gave us one, otherwise when we first saw it."""
        return date_of(self.published_at) or date_of(self.first_seen)

    def to_dict(self) -> dict[str, Any]:
        return {
            "item_id": self.item_id,
            "source_id": self.source_id,
            "source_name": self.source_name,
            "section": self.section,
            "method": self.method,
            "source_weight": self.source_weight,
            "title": self.title,
            "url": self.url,
            "normalized_url": self.normalized_url,
            "published_at": self.published_at,
            "first_seen": self.first_seen,
            "last_seen": self.last_seen,
            "summary": self.summary,
            "author": self.author,
            "score": self.score,
            "extra": self.extra or None,
            "has_content": self.has_content,
            "routable": self.routable,
        }
