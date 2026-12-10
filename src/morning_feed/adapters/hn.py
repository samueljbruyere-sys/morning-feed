"""Hacker News via the Algolia search API. No key, no scraping, no drama."""

from __future__ import annotations

from ..errors import FetchError
from ..models import Item, Source
from ..time_utils import iso, parse_iso
from .base import FetchContext, register

DEFAULT_ENDPOINT = "https://hn.algolia.com/api/v1/search"


@register("hn_api")
def fetch(source: Source, ctx: FetchContext) -> list[Item]:
    endpoint = str(source.options.get("endpoint") or DEFAULT_ENDPOINT)
    params = {
        "tags": source.options.get("tags", "front_page"),
        "hitsPerPage": int(source.options.get("max_items", 30)),
    }
    response = ctx.http.get(endpoint, params=params)
    try:
        payload = response.json()
    except ValueError as exc:
        raise FetchError(f"{source.id}: response was not JSON ({exc})") from exc

    hits = payload.get("hits") or []
    if not hits:
        raise FetchError(f"{source.id}: API returned no hits")

    items: list[Item] = []
    for hit in hits:
        object_id = hit.get("objectID")
        title = hit.get("title") or hit.get("story_title")
        if not object_id or not title:
            continue
        discussion = f"https://news.ycombinator.com/item?id={object_id}"
        created = parse_iso(hit.get("created_at"))
        items.append(
            Item(
                source_id=source.id,
                title=str(title),
                url=str(hit.get("url") or discussion),
                published_at=iso(created) if created else None,
                summary=None,
                author=hit.get("author"),
                score=float(hit.get("points") or 0),
                extra={
                    "discussion_url": discussion,
                    "comments": hit.get("num_comments"),
                },
            )
        )
    return items
