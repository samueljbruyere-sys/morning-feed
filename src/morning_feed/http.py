"""A thin, polite HTTP client. One session, honest user agent, one retry.

Two politeness rules that turned out to matter:

1. **Neutral user agent.** One outlet's WAF returns 403 for any UA containing
   the word "harvester". We are a personal feed reader, so we say exactly that.
   We do not pretend to be a browser.
2. **Per-host throttle.** At most two in-flight requests per host and a short
   gap between them, so a burst of parallel fetches doesn't look like an
   attack on one small-town server.
"""

from __future__ import annotations

import threading
import time
from contextlib import contextmanager
from typing import Any, Iterator
from urllib.parse import urlsplit

import requests

from .errors import FetchError

USER_AGENT = "morning-feed/0.1 (personal feed reader; one user)"
RETRY_STATUSES = {429, 500, 502, 503, 504}


class Http:
    def __init__(
        self,
        timeout: float = 20.0,
        retries: int = 1,
        user_agent: str = USER_AGENT,
        per_host_concurrency: int = 2,
        per_host_delay: float = 0.4,
    ) -> None:
        self.timeout = timeout
        self.retries = retries
        self.per_host_delay = per_host_delay
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent})
        self._semaphores: dict[str, threading.Semaphore] = {}
        self._last_request: dict[str, float] = {}
        self._guard = threading.Lock()
        self._per_host_concurrency = per_host_concurrency

    @contextmanager
    def _host_slot(self, url: str) -> Iterator[None]:
        host = urlsplit(url).hostname or ""
        with self._guard:
            semaphore = self._semaphores.get(host)
            if semaphore is None:
                semaphore = threading.Semaphore(self._per_host_concurrency)
                self._semaphores[host] = semaphore
        semaphore.acquire()
        try:
            with self._guard:
                wait = self.per_host_delay - (time.monotonic() - self._last_request.get(host, 0.0))
            if wait > 0:
                time.sleep(wait)
            with self._guard:
                self._last_request[host] = time.monotonic()
            yield
        finally:
            semaphore.release()

    def get(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> requests.Response:
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                with self._host_slot(url):
                    response = self.session.get(
                        url, params=params, headers=headers, timeout=self.timeout
                    )
            except requests.RequestException as exc:
                last_error = exc
                if attempt < self.retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
            if response.status_code in RETRY_STATUSES and attempt < self.retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            if response.status_code >= 400:
                raise FetchError(f"HTTP {response.status_code} for {url}")
            return response
        raise FetchError(f"request failed for {url}: {last_error}")

    def close(self) -> None:
        self.session.close()
