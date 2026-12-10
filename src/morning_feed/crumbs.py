"""Crumb and concept libraries: loading, validation, deterministic rotation.

Two small libraries with opposite jobs:

* **crumbs** are implicit. The editor weaves one, unlabelled, into an ordinary
  sentence. Nothing announces it and nothing explains it.
* **concepts** are explicit. He asked what agents are, so one idea a day is
  allowed to be obvious.

Rotation is a plain modulo of the date, so the same day always yields the same
pick and the whole library cycles before anything repeats.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Sequence, TypeVar

import yaml

from .errors import ConfigError

MAX_LEVEL = 4


@dataclass(frozen=True)
class Crumb:
    id: str
    level: int
    crumb: str
    concept: str
    teaches: str
    explain: str
    spoiler_safe: bool
    spoiler_note: str | None = None


@dataclass(frozen=True)
class Concept:
    id: str
    title: str
    body: str
    try_ask: str


T = TypeVar("T")


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigError(f"config file not found: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path.name} is not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path.name} must contain a mapping at the top level")
    return data


def load_crumbs(path: Path) -> list[Crumb]:
    data = _read_yaml(path)
    raw = data.get("crumbs")
    if not isinstance(raw, list) or not raw:
        raise ConfigError(f"{path.name}: expected a non-empty 'crumbs' list")

    crumbs: list[Crumb] = []
    seen: set[str] = set()
    for index, entry in enumerate(raw, start=1):
        if not isinstance(entry, dict):
            raise ConfigError(f"{path.name}: crumb #{index} is not a mapping")
        for required in ("id", "level", "crumb", "concept", "teaches", "explain", "spoiler_safe"):
            if required not in entry:
                raise ConfigError(f"{path.name}: crumb #{index} is missing '{required}'")
        crumb_id = str(entry["id"]).strip()
        if crumb_id in seen:
            raise ConfigError(f"{path.name}: duplicate crumb id '{crumb_id}'")
        seen.add(crumb_id)
        try:
            level = int(entry["level"])
        except (TypeError, ValueError) as exc:
            raise ConfigError(f"{path.name}: crumb '{crumb_id}' has a non-numeric level") from exc
        if not 1 <= level <= MAX_LEVEL:
            raise ConfigError(
                f"{path.name}: crumb '{crumb_id}' level must be 1..{MAX_LEVEL}, got {level}"
            )
        if not isinstance(entry["spoiler_safe"], bool):
            raise ConfigError(f"{path.name}: crumb '{crumb_id}' spoiler_safe must be true or false")
        for field in ("crumb", "concept", "teaches", "explain"):
            if not str(entry[field]).strip():
                raise ConfigError(f"{path.name}: crumb '{crumb_id}' has an empty '{field}'")
        crumbs.append(
            Crumb(
                id=crumb_id,
                level=level,
                crumb=str(entry["crumb"]).strip(),
                concept=str(entry["concept"]).strip(),
                teaches=str(entry["teaches"]).strip(),
                explain=str(entry["explain"]).strip(),
                spoiler_safe=bool(entry["spoiler_safe"]),
                spoiler_note=(
                    str(entry["spoiler_note"]).strip() if entry.get("spoiler_note") else None
                ),
            )
        )
    return crumbs


def load_concepts(path: Path) -> list[Concept]:
    data = _read_yaml(path)
    raw = data.get("concepts")
    if not isinstance(raw, list) or not raw:
        raise ConfigError(f"{path.name}: expected a non-empty 'concepts' list")

    concepts: list[Concept] = []
    seen: set[str] = set()
    for index, entry in enumerate(raw, start=1):
        if not isinstance(entry, dict):
            raise ConfigError(f"{path.name}: concept #{index} is not a mapping")
        for required in ("id", "title", "body", "try"):
            if required not in entry:
                raise ConfigError(f"{path.name}: concept #{index} is missing '{required}'")
        concept_id = str(entry["id"]).strip()
        if concept_id in seen:
            raise ConfigError(f"{path.name}: duplicate concept id '{concept_id}'")
        seen.add(concept_id)
        concepts.append(
            Concept(
                id=concept_id,
                title=str(entry["title"]).strip(),
                body=str(entry["body"]).strip(),
                try_ask=str(entry["try"]).strip(),
            )
        )
    return concepts


def pick_for_date(items: Sequence[T], day: date) -> T | None:
    """Deterministic rotation: the whole library cycles before anything repeats."""
    if not items:
        return None
    return items[day.toordinal() % len(items)]


def eligible_crumbs(
    crumbs: Sequence[Crumb], *, max_level: int, spoiler_free: bool = True
) -> list[Crumb]:
    """Crumbs at or below the current rung of the ladder, spoiler-free by default."""
    return [
        crumb
        for crumb in crumbs
        if crumb.level <= max_level and (crumb.spoiler_safe or not spoiler_free)
    ]
