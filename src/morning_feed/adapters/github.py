"""GitHub adapters: watched-repo releases and fresh-repo search.

Both use the official API. Unauthenticated limits are 60/hr (core) and
10/min (search), which is why the ingest loop caches fetches and why
GITHUB_TOKEN in .env is a good idea.
"""

from __future__ import annotations

from datetime import timedelta

from ..errors import FetchError
from ..models import Item, Source
from ..text import html_to_text
from ..time_utils import iso, parse_iso
from .base import FetchContext, register

API_ROOT = "https://api.github.com"


def _headers(ctx: FetchContext) -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    token = ctx.github_token
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _json(response, source: Source):
    try:
        return response.json()
    except ValueError as exc:
        raise FetchError(f"{source.id}: GitHub response was not JSON ({exc})") from exc


@register("github_releases")
def fetch_releases(source: Source, ctx: FetchContext) -> list[Item]:
    repo = str(source.options.get("repo") or "").strip()
    if not repo or "/" not in repo:
        raise FetchError(f"{source.id}: options.repo must look like 'owner/name'")

    response = ctx.http.get(
        f"{API_ROOT}/repos/{repo}/releases",
        params={"per_page": int(source.options.get("max_items", 5))},
        headers=_headers(ctx),
    )
    payload = _json(response, source)
    if not isinstance(payload, list):
        raise FetchError(f"{source.id}: unexpected releases payload")

    include_prereleases = bool(source.options.get("include_prereleases", False))
    items: list[Item] = []
    for release in payload:
        if release.get("draft"):
            continue
        if release.get("prerelease") and not include_prereleases:
            continue
        published = parse_iso(release.get("published_at"))
        tag = release.get("tag_name") or "?"
        name = release.get("name") or tag
        items.append(
            Item(
                source_id=source.id,
                title=f"{repo} {tag}: {name}",
                url=str(release.get("html_url") or f"https://github.com/{repo}/releases"),
                published_at=iso(published) if published else None,
                summary=html_to_text(release.get("body"), max_chars=700) or None,
                author=(release.get("author") or {}).get("login"),
                score=None,
                extra={
                    "repo": repo,
                    "tag": tag,
                    "prerelease": bool(release.get("prerelease")),
                },
            )
        )
    if not items:
        raise FetchError(f"{source.id}: no releases returned for {repo}")
    return items


@register("github_search")
def fetch_search(source: Source, ctx: FetchContext) -> list[Item]:
    template = str(source.options.get("query") or "created:>{since} stars:>50")
    days = int(source.options.get("days", 3))
    since = (ctx.now - timedelta(days=days)).date().isoformat()
    query = template.format(since=since)

    response = ctx.http.get(
        f"{API_ROOT}/search/repositories",
        params={
            "q": query,
            "sort": "stars",
            "order": "desc",
            "per_page": int(source.options.get("max_items", 20)),
        },
        headers=_headers(ctx),
    )
    payload = _json(response, source)
    results = payload.get("items") or []
    if not results:
        raise FetchError(f"{source.id}: search returned nothing for query {query!r}")

    items: list[Item] = []
    for repo in results:
        created = parse_iso(repo.get("created_at"))
        full_name = repo.get("full_name") or "?"
        description = (repo.get("description") or "").strip()
        title = f"{full_name} — {description}" if description else full_name
        items.append(
            Item(
                source_id=source.id,
                title=title[:300],
                url=str(repo.get("html_url") or f"https://github.com/{full_name}"),
                published_at=iso(created) if created else None,
                summary=description or None,
                author=(repo.get("owner") or {}).get("login"),
                score=float(repo.get("stargazers_count") or 0),
                extra={
                    "language": repo.get("language"),
                    "stars": repo.get("stargazers_count"),
                    "forks": repo.get("forks_count"),
                    "topics": repo.get("topics") or [],
                },
            )
        )
    return items
