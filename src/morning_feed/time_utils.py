"""Time helpers. Everything is UTC, everything is ISO-8601, no surprises."""

from __future__ import annotations

import time as _time
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    """Serialize to a Z-suffixed UTC string with second precision."""
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def struct_to_iso(value: _time.struct_time | tuple | None) -> str | None:
    """feedparser hands us time.struct_time in UTC. Convert, or admit defeat."""
    if not value:
        return None
    try:
        return iso(datetime(*value[:6], tzinfo=timezone.utc))
    except (TypeError, ValueError):
        return None


def parse_iso(value: str | None) -> datetime | None:
    """Parse the date formats feeds actually use. Returns UTC or None."""
    if not value:
        return None
    text = value.strip()
    if not text:
        return None
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    parsed: datetime | None = None
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        try:
            parsed = parsedate_to_datetime(value)
        except (TypeError, ValueError):
            return None
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def date_of(value: str | None) -> date | None:
    parsed = parse_iso(value)
    return parsed.date() if parsed else None


def run_id(now: datetime | None = None) -> str:
    return (now or utc_now()).strftime("run-%Y%m%d-%H%M%S")
