"""URL normalization: the quiet hero of any de-duplication story."""

from __future__ import annotations

import hashlib
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Parameters that change the URL without changing the story.
TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "utm_id",
    "utm_name",
    "ref",
    "ref_src",
    "ref_url",
    "referrer",
    "source",
    "fbclid",
    "gclid",
    "dclid",
    "msclkid",
    "mc_cid",
    "mc_eid",
    "igshid",
    "si",
    "feature",
    "cmpid",
    "ncid",
    "ocid",
    "rss",
}

_DEFAULT_PORTS = {"http": 80, "https": 443}


def normalize_url(url: str) -> str:
    """Return a canonical key for *url*, suitable for de-duplication.

    Lowercases scheme/host, drops ``www.``, drops default ports, drops the
    fragment, drops tracking parameters, sorts the rest, trims trailing
    slashes, and forces https so that the http/https twins of one page
    collapse into a single key.
    """
    if not url:
        return ""
    parts = urlsplit(url.strip())
    scheme = (parts.scheme or "https").lower()
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    netloc = host
    try:
        port = parts.port
    except ValueError:
        port = None
    if port and port != _DEFAULT_PORTS.get(scheme):
        netloc = f"{host}:{port}"

    path = parts.path or "/"
    if len(path) > 1:
        path = path.rstrip("/") or "/"

    pairs = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if key.lower() not in TRACKING_PARAMS
    ]
    query = urlencode(sorted(pairs))

    return urlunsplit(("https", netloc, path, query, ""))


def item_id_for(url: str) -> str:
    """Stable short id derived from the normalized URL."""
    return hashlib.sha1(normalize_url(url).encode("utf-8")).hexdigest()[:12]
