# morning-feed

A local-first harvester that reads the internet so you don't have to, then
hands a ranked, de-duplicated skeleton to something with taste (you, or an
agent following `.agents/skills/morning-feed-editor`) to turn into a daily
issue worth reading.

**Dry-run edition.** Operator profile, local Markdown, nothing sent anywhere.
The point of this phase is to find out which feeds are worth a damn before we
clone the engine for anyone else.

## Why

Opening forty tabs is not a morning routine. It's a cry for help.

## Quick start

```bash
cd ~/Work/morning-feed
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

cp .env.example .env && chmod 600 .env   # optional: add GITHUB_TOKEN
.venv/bin/mf sources --check             # which feeds are actually alive?
.venv/bin/mf ingest                      # harvest
.venv/bin/mf digest --on 2026-12-09      # ranked skeleton for a date
.venv/bin/mf stats                       # what did we actually collect?
```

Then write `editorial/2026-12-09-morning-feed.md` from
`data/digests/2026-12-09.md` using the `morning-feed-editor` skill.

`./scripts/daily.sh [YYYY-MM-DD]` does ingest + digest in one go.

## Commands

| Command | What it does |
|---|---|
| `mf ingest [--source ID] [--force]` | Fetch enabled sources into `data/`. One bad feed never kills the run. |
| `mf sources [--check] [--all] [--json]` | List sources, or fetch each one live and report which are alive. |
| `mf query source <id>` | Items from one source |
| `mf query keyword <term> [--source ID]` | Search titles and summaries |
| `mf query archive --on D \| --from D --to D` | Items by publication date |
| `mf read <source> <item_id>` | One item, with its stored article text |
| `mf digest [--on D] [--top N] [--no-fetch-content]` | Build the digest skeleton |
| `mf render [--on D] [--out DIR]` | Turn a digest into a static HTML page (see below) |
| `mf stats` | Counts by source, section, and date |

Add `--json` to queries for machine-readable output. `--serious` (or
`MF_SERIOUS=1`) removes the jokes, for when you're piping output into something
that didn't ask for them.

## The pretty view (OpenUI)

`mf render` converts a digest into **OpenUI Lang** — deterministically, with no
model in the loop — and writes a static page you can open offline:

```bash
./scripts/setup-viewer.sh          # once: installs and vendors the OpenUI bundle
.venv/bin/mf render --on 2026-12-09
xdg-open viewer/feed-2026-12-09.html
```

What that gives you, and what it deliberately doesn't:

- **No LLM.** The digest is already structured, so the UI is generated from it.
  Same input, same program, every time. A model would only add latency, tokens
  and the chance of inventing a headline.
- **No network.** The OpenUI bundle is vendored locally, so the page makes zero
  third-party requests. Verified: the only requests are the HTML, the CSS and
  the bundle, all `file://`.
- **No telemetry.** `@openuidev/lang-core` ships an install-time telemetry
  postinstall; `setup-viewer.sh` installs with `--ignore-scripts` and sets
  `OPENUI_TELEMETRY_DISABLED=1`. We also avoid `Card.sources`, which fetches
  favicons from `google.com`.
- **Feedback buttons work offline.** "More like this" / "Less like this" fire an
  action event that the page records in `localStorage`; nothing is sent
  anywhere. "Read" hands the URL to the host, because `@OpenUrl` does not open
  anything by itself.
- **The page follows OpenUI's theme token** rather than hardcoding colours, so
  it renders correctly in light and dark mode.

Validate a generated program against the real component library:

```bash
cd viewer && node tools/validate.mjs feed-2026-12-09.oui
```

`viewer/tools/dump-schema.mjs` prints every component and prop in the library —
useful when extending the generator.

## How it works

```
config/sources.yaml ──► ingest ──► data/sources/<id>/items/<id>/meta.json
                                        │
config/profile.yaml ──► digest ─────────┴──► data/digests/<date>.md  ──► editorial/<date>-morning-feed.md
```

- **Config-driven.** Adding a source means adding lines to `sources.yaml`, not
  writing Python. Four methods exist: `rss`, `hn_api`, `github_releases`,
  `github_search`.
- **Local-first.** Everything lands as JSON + Markdown under `data/`
  (git-ignored). No database, no cloud, no account.
- **One method per source, no silent fallback.** A source that breaks says so.
- **De-duplication.** URLs are normalized (tracking params, `www.`, http/https,
  trailing slashes) and identical titles across sources collapse into one entry
  with the others credited.
- **Never twice.** `data/digests/emitted.jsonl` remembers what previous issues
  used, so a story can't show up in two issues.
- **Polite.** One session, honest user agent, 20s timeouts, one retry, a 30
  minute per-source fetch cache, and article text fetched once per selected
  item.

## Layout

```
morning-feed/
├── config/
│   ├── sources.yaml          # the feed registry (add lines, not code)
│   └── profile.yaml          # sections, weights, routing, avoid list
├── src/morning_feed/         # implementation
│   ├── adapters/             # rss, hn, github
│   ├── storage.py            # flat-file store
│   ├── ingest.py             # harvest
│   ├── digest.py             # rank, route, collapse, render skeleton
│   ├── openui.py             # digest → OpenUI Lang (deterministic)
│   ├── render.py             # OpenUI Lang → static offline page
│   └── cli.py                # `mf`
├── .agents/skills/morning-feed-editor/SKILL.md
├── editorial/                # the human issues (tracked)
├── viewer/                   # rendered pages + OpenUI tooling
│   ├── feed-<date>.oui       # generated OpenUI Lang program
│   ├── feed-<date>.html      # static page (opens offline)
│   ├── tools/                # validate.mjs, dump-schema.mjs
│   └── vendor/               # vendored bundle (git-ignored, see setup script)
├── data/                     # harvested internet (ignored)
├── docs/dry-run-report.md    # verdict on sources, X radar, SE Manitoba
├── scripts/                  # daily.sh, setup-viewer.sh
└── tests/                    # pytest, no network
```

## Known limits (stated, not hidden)

- **X is not ingested.** There is no free tier; the paid API is the only
  legitimate route. `sources.yaml` carries a disabled entry and the dry-run
  report carries the cost verdict.
- **Paywalled sources** are title/link only. We don't pretend otherwise.
- **Article extraction is crude.** `<article>`/`<main>` if present, else the
  body. It will occasionally hand you a cookie banner.
- **Undated items** are filed under the date we first saw them.
- **Municipal sites in the SE Manitoba slice** are mostly HTML-only. The
  radar test exists to find out whether feeds alone can carry it.

## Development

```bash
.venv/bin/pytest              # tests, no network
.venv/bin/ruff check .        # lint
.venv/bin/ruff format .       # format
```

Style: Python 3.10+, 100-char lines, small testable helpers, no cross-module
shortcuts. Tests must not touch the network; use fixtures.

## License

MIT, for whatever that's worth on a project this young.
