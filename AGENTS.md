# Repository Guidelines

## Project structure

- `config/sources.yaml` — the feed registry. Adding a source is a config change.
- `config/profile.yaml` — sections, weights, keyword routing, avoid list, register.
- `src/morning_feed/` — implementation. `adapters/` holds one module per fetch method.
- `data/` — harvested artifacts, git-ignored. Treat as disposable and rebuildable.
- `editorial/` — human-written daily issues, tracked. Never edit `data/digests/*.md`
  by hand; write the issue instead.
- `.agents/skills/morning-feed-editor/` — the editorial workflow for agents.
- `docs/dry-run-report.md` — verdict on sources and feasibility.

## Commands

```bash
.venv/bin/mf sources --check          # validate feeds live
.venv/bin/mf ingest                   # harvest (30-min per-source cache)
.venv/bin/mf digest --on YYYY-MM-DD   # ranked skeleton for a date
.venv/bin/mf render --on YYYY-MM-DD   # static OpenUI page (needs scripts/setup-viewer.sh once)
.venv/bin/mf stats                    # what is in the store
.venv/bin/pytest                      # tests, no network
.venv/bin/ruff check . && .venv/bin/ruff format .
(cd viewer && node tools/validate.mjs feed-YYYY-MM-DD.oui)   # validate a program
```

## Conventions

- Python 3.10+, 4-space indent, 100-char lines, ruff for lint and import order.
- Prefer small, testable helpers. One retrieval method per source, no runtime
  fallback — a broken source fails visibly and the run continues.
- Everything is UTC and ISO-8601. Store `Z`-suffixed timestamps.
- New behaviour needs a focused test. Tests must not hit the network; use
  fixtures under `tests/fixtures/`.

## Viewer / OpenUI rules

- The OpenUI program is **generated deterministically** from the digest JSON.
  Never route it through a model: no latency, no tokens, no invented headlines.
- The page must stay offline: vendored bundle, no CDN, no `Card.sources`
  (it fetches favicons from Google). `scripts/setup-viewer.sh` installs with
  `--ignore-scripts` because `@openuidev/lang-core` ships install telemetry.
- Do not add `@openuidev/observability-cloud` or route inference through
  OpenUI Gateway: both send data to Thesys, which the client agreement does not
  allow.
- Validate any generated program with `viewer/tools/validate.mjs` before
  committing a change to the generator.
- Commit style: short imperative subjects, `feat:` / `fix:` / `docs:` / `chore:`
  / `refactor:` prefixes.

## Editing rules for agents

- Never invent content. The digest skeleton is machine output; the issue in
  `editorial/` is written by following the `morning-feed-editor` skill.
- Never commit `data/` or `.env`.
- If a source is dead, disable it in `sources.yaml` with a `notes:` line saying
  why. Do not quietly delete entries — the dry-run report depends on them.
