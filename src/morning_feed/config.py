"""Config loading. Fails loudly, because a silently wrong feed list is worse
than a loud error at 7am."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from .errors import ConfigError
from .models import Profile, Route, Section, Source

KNOWN_METHODS = {"rss", "hn_api", "github_releases", "github_search"}

DEFAULT_ROOT = Path(__file__).resolve().parents[2]


def project_root() -> Path:
    return Path(os.environ.get("MF_ROOT", DEFAULT_ROOT))


def config_dir() -> Path:
    return project_root() / "config"


def data_dir() -> Path:
    return Path(os.environ.get("MF_DATA", project_root() / "data"))


def editorial_dir() -> Path:
    return project_root() / "editorial"


def load_dotenv(path: Path | None = None) -> dict[str, str]:
    """Minimal .env reader. Sets os.environ without clobbering real env vars."""
    target = path or (project_root() / ".env")
    values: dict[str, str] = {}
    if not target.exists():
        return values
    for raw in target.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if not key:
            continue
        values[key] = value
        os.environ.setdefault(key, value)
    return values


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigError(f"config file not found: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path.name} is not valid YAML: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path.name} must contain a mapping at the top level")
    return data


def load_sources(path: Path | None = None) -> list[Source]:
    target = path or (config_dir() / "sources.yaml")
    data = _read_yaml(target)
    raw_sources = data.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        raise ConfigError(f"{target.name}: expected a non-empty 'sources' list")

    default_options = (data.get("defaults") or {}).get("options") or {}
    sources: list[Source] = []
    seen: set[str] = set()

    for index, entry in enumerate(raw_sources, start=1):
        if not isinstance(entry, dict):
            raise ConfigError(f"{target.name}: source #{index} is not a mapping")
        for required in ("id", "method"):
            if required not in entry:
                raise ConfigError(f"{target.name}: source #{index} is missing '{required}'")
        source_id = str(entry["id"]).strip()
        method = str(entry["method"]).strip()
        if not source_id:
            raise ConfigError(f"{target.name}: source #{index} has an empty id")
        if source_id in seen:
            raise ConfigError(f"{target.name}: duplicate source id '{source_id}'")
        seen.add(source_id)
        if method not in KNOWN_METHODS:
            known = ", ".join(sorted(KNOWN_METHODS))
            raise ConfigError(
                f"{target.name}: source '{source_id}' uses unknown method "
                f"'{method}' (known: {known})"
            )
        options = {**default_options, **(entry.get("options") or {})}
        try:
            weight = float(entry.get("weight", 1.0))
        except (TypeError, ValueError) as exc:
            raise ConfigError(
                f"{target.name}: source '{source_id}' has a non-numeric weight"
            ) from exc
        sources.append(
            Source(
                id=source_id,
                name=str(entry.get("name") or source_id),
                method=method,
                url=str(entry.get("url") or ""),
                section=str(entry.get("section") or "general"),
                weight=weight,
                enabled=bool(entry.get("enabled", True)),
                notes=entry.get("notes"),
                options=options,
            )
        )
    return sources


def load_profile(path: Path | None = None) -> Profile:
    target = path or (config_dir() / "profile.yaml")
    data = _read_yaml(target)

    raw_sections = data.get("sections")
    if not isinstance(raw_sections, list) or not raw_sections:
        raise ConfigError(f"{target.name}: expected a non-empty 'sections' list")

    sections: list[Section] = []
    section_ids: set[str] = set()
    for index, entry in enumerate(raw_sections, start=1):
        if not isinstance(entry, dict) or "id" not in entry:
            raise ConfigError(f"{target.name}: section #{index} needs an 'id'")
        section_id = str(entry["id"]).strip()
        if section_id in section_ids:
            raise ConfigError(f"{target.name}: duplicate section id '{section_id}'")
        section_ids.add(section_id)
        try:
            weight = float(entry.get("weight", 1.0))
            max_items = int(entry.get("max_items", 5))
        except (TypeError, ValueError) as exc:
            raise ConfigError(
                f"{target.name}: section '{section_id}' has a non-numeric weight/max_items"
            ) from exc
        sections.append(
            Section(
                id=section_id,
                title=str(entry.get("title") or section_id.replace("_", " ").title()),
                weight=weight,
                max_items=max_items,
            )
        )

    routes: list[Route] = []
    for index, entry in enumerate(data.get("routing") or [], start=1):
        if not isinstance(entry, dict) or "section" not in entry:
            raise ConfigError(f"{target.name}: routing rule #{index} needs a 'section'")
        route_section = str(entry["section"])
        if route_section not in section_ids:
            raise ConfigError(
                f"{target.name}: routing rule #{index} points at unknown section '{route_section}'"
            )
        keywords = entry.get("keywords") or []
        if not isinstance(keywords, list) or not keywords:
            raise ConfigError(f"{target.name}: routing rule #{index} needs a 'keywords' list")
        exclude = entry.get("exclude") or []
        if not isinstance(exclude, list):
            raise ConfigError(f"{target.name}: routing rule #{index} 'exclude' must be a list")
        routes.append(
            Route(
                section=route_section,
                keywords=tuple(str(keyword) for keyword in keywords),
                exclude=tuple(str(keyword) for keyword in exclude),
            )
        )

    avoid_raw = data.get("avoid") or []
    if not isinstance(avoid_raw, list):
        raise ConfigError(f"{target.name}: 'avoid' must be a list")

    try:
        max_total = int(data.get("max_total", 30))
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{target.name}: 'max_total' must be an integer") from exc

    try:
        max_per_source = int(data.get("max_per_source", 2))
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{target.name}: 'max_per_source' must be an integer") from exc
    if max_per_source < 1:
        raise ConfigError(f"{target.name}: 'max_per_source' must be at least 1")

    return Profile(
        issue_title=str(data.get("issue_title") or "Morning Feed"),
        register=str(data.get("register") or "technical"),
        max_total=max_total,
        sections=tuple(sections),
        routes=tuple(routes),
        avoid=tuple(str(item) for item in avoid_raw),
        max_per_source=max_per_source,
    )


def validate_sources_against_profile(sources: list[Source], profile: Profile) -> list[str]:
    """Return human-readable warnings (empty list == all good)."""
    warnings: list[str] = []
    known_sections = {section.id for section in profile.sections}
    for source in sources:
        if source.section not in known_sections:
            warnings.append(
                f"source '{source.id}' points at unknown section '{source.section}' "
                f"(known: {', '.join(sorted(known_sections))})"
            )
        if source.enabled and not source.url:
            warnings.append(f"source '{source.id}' is enabled but has no url")
    return warnings
