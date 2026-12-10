"""Adapter registry and the context object handed to every fetcher."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from ..errors import ConfigError
from ..http import Http
from ..models import Item, Source


@dataclass(frozen=True)
class FetchContext:
    http: Http
    run_id: str
    now: datetime

    @property
    def github_token(self) -> str | None:
        return os.environ.get("GITHUB_TOKEN") or None


Fetcher = Callable[[Source, FetchContext], list[Item]]

ADAPTERS: dict[str, Fetcher] = {}


def register(method: str) -> Callable[[Fetcher], Fetcher]:
    def decorator(func: Fetcher) -> Fetcher:
        ADAPTERS[method] = func
        return func

    return decorator


def get_adapter(method: str) -> Fetcher:
    try:
        return ADAPTERS[method]
    except KeyError as exc:
        known = ", ".join(sorted(ADAPTERS))
        raise ConfigError(f"no adapter registered for method '{method}' (known: {known})") from exc


# Importing the modules populates the registry.
from . import github, hn, rss  # noqa: E402,F401
