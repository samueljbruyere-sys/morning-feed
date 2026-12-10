# Dry-run report — morning-feed

**Run:** 2026-12-09 · one harvest, three backfilled issues (2026-12-07/08/09)
**Verdict:** the engine works and is worth cloning for the client — with four changes (below).

## What we actually ran

| Metric | Value |
|---|---|
| Sources configured | 60 |
| Sources enabled | 46 |
| `mf sources --check` failures (enabled) | 0 |
| Ingest failures | 0 |
| Items harvested | 792 |
| Candidates per issue | 52 / 184 / 169 |
| Selected per issue | 27 / 30 / 30 |
| Issues written | 3 (`editorial/2026-12-07…09-morning-feed.md`) |

Caveat that colours everything below: **the three issues were backfilled from a single harvest**, so day-one thinness and the long "silent source" lists are artifacts of feed archive depth, not evidence about the sources.

## 1. Sources: what to keep, fix, cut

**Fixed during the run** (my first guesses were wrong; `--check` found the truth):

| Source | Was | Now |
|---|---|---|
| LangChain blog | `blog.langchain.dev/rss/` (HTML) | `www.langchain.com/blog/rss.xml` |
| The Register | `/Software/AI/headlines.atom` (404) | `/headlines.atom` (whole site; routing files the AI items) |
| NIST | `/artificial-intelligence/rss.xml` (404) | `/news-events/news/rss.xml` |
| CBC Manitoba | `/web/feed/rss-topstories-manitoba` (404) | `/cmlink/rss-canada-manitoba` |
| CBC Politics | `/web/feed/rss-topstories-politics` (404) | `/cmlink/rss-politics` |
| Sagkeeng | assumed no feed | `sagkeeng.ca/rss` — works, current |
| Steinbach Online | assumed no feed | `/rss/local-news`, `/rss/ag-news`, `/rss/community` — all real |

**Keep (46 enabled, all healthy).** Notable performers: Simon Willison, Latent Space, Hugging Face, OpenAI News, DeepMind, CISA, Krebs, PortSwigger, arXiv cs.CR, Phoronix, Arch News, Lobsters, Hacker News, Ars, MIT Tech Review, plus the Manitoba set above.

**Disabled with reasons recorded in `sources.yaml`** (not deleted — the report depends on them):

- **Anthropic news** — no feed at any of five probed paths; site is JS-rendered. Needs an HTML adapter or a manual note.
- **Tech Policy Press**, **Stanford HAI** — return HTML at every feed path.
- **Province of Manitoba news** — HTML at every RSS path tried. **Highest-value adapter to build**: grants and policy are exactly what a local radar needs.
- **Travel Manitoba** — 404 everywhere.
- **Manitoba Co-operator** — 403 to our user agent; would need browser-grade fetching, which we are not doing.
- **Municipal sites** — Powerview-Pine Falls, Lac du Bonnet, Beausejour, Pinawa: no feeds, and two of the domains I assumed don't even resolve. **Verify the real URLs before building anything.**
- **Winnipeg Free Press** — paywalled.
- **X** — see §3.

**Cut or downgrade:** `globalnews_canada` (national feed; contributed mostly celebrity and sports noise). Keep `cbc_politics` at low weight — it delivered the Bank of Canada rate decision, the single most business-relevant item in three days.

## 2. SE Manitoba radar: partially feasible

**What works:** CBC Manitoba (20 items), Steinbach Online local/ag/community (12 each), Sagkeeng (10), CBC Politics (20, national).

**Real local signal exists.** Across three days the slice surfaced: a 2027 Southeastern Manitoba Festival with volunteer demand, a province-wide Bell MTS outage, an RCMP Checkstop campaign, a Lifesaving Society ice-safety warning for southeastern Manitoba, a Bank of Canada rate hike, a $74M Gates Foundation grant to the University of Manitoba, a Manitoba Municipal Administrators warning about CAO turnover, and a Sagkeeng health-centre job posting.

**Three problems, all fixable:**

1. **The slice gets starved.** On Dec 8 there were 35 local candidates and only 4 made the issue; on Dec 9, 22 candidates and 5 made it. The global total cap trims by score, and the local section's weight is low — so the radar loses to agent news. **Fix: a dedicated quota for the local section, exempt from the global cap, and a higher weight.**
2. **It sweeps up the wrong things.** Crime, court, missing persons, animal cruelty, celebrity and sports items all arrived. A client profile needs explicit avoid rules, or the radar reads like a police blotter.
3. **The best source isn't a feed.** Provincial grants and policy live in HTML. Until that adapter exists, the radar is "local news plus Steinbach," not "local opportunity."

**Verdict:** worth building, but not on feeds alone. Budget for (a) the Manitoba government HTML adapter, (b) verified municipal URLs, (c) avoid rules, (d) a quota.

## 3. X radar: no longer a wall, now a meter

X retired its fixed plans during 2026 and bills pay-per-use from prepaid credits (checked against X's pricing docs, December 2026 — the Developer Console is the final word):

| Operation | Price |
|---|---|
| Read a post | $0.005 per post returned |
| Read a user / follower | $0.010 per resource |
| Read a post that arrives with its author profile | +$0.010 (since 22 Nov 2026) |
| Create a post | $0.015 ($0.20 if it contains a URL) |
| Cap | 3M post reads per billing cycle |

No free tier; new accounts get up to $70 in one-time credits that expire in three months.

**Cost for one client's radar:** a watched list of 10–20 accounts plus two or three searches, roughly 500 posts/day, lands near **$75/month**. It scales linearly per client, so it belongs in the per-client cost line, not in a shared budget.

**Recommendation:** enable it for a small, deliberate list with a spending cap set in the console. Official API only — no scraping, no mirrors. Leave it off until the client profile exists, because the value depends entirely on *whose* accounts you watch.

## 4. Engineering findings (fixed during the run)

- **User-agent keyword block.** One outlet returns 403 to any UA containing the word "harvester". Fixed with a neutral, accurate UA (`personal feed reader; one user`). We do not spoof browsers.
- **Per-host throttling added.** Max two in-flight requests per host and a 0.4s gap, so a parallel burst doesn't look like an attack on a small-town server.
- **Substring routing was broken.** `nist` matched "si**nist**er" and "admi**nist**ration"; `rce` matched "sou**rce**" and "enfo**rce**ment"; `agent` would have matched "re**agent**s". Four items were mis-filed on Dec 8. Fixed with word-boundary matching (plus an optional plural), per-route `exclude` lists, and a rule that section-specific sources are never re-routed.
- **One prolific source took over a section.** Simon Willison filed five posts on Dec 7 and occupied five of seven agent slots. Fixed with a per-source cap (default 2).
- **Undated items** are filed under their ingest date; the funnel reports the count so it can't hide.

## 5. Quality findings (still open)

- **The GitHub radar needs a credibility screen.** Dec 7's items were one-day-old repos with four-figure star counts, star-to-fork ratios that don't look organic, and missing language detection (one had 767 watchers against 15 forks). Dec 8's looked more plausible. Add forks-to-stars, commit count, watcher anomalies and language detection before this radar earns trust.
- **Near-duplicate stories aren't merged.** CBC Manitoba and CBC Politics both carried the same premiers story under different URLs; URL and exact-title collapsing missed it. Needs title similarity.
- **Article extraction is crude.** `<article>`/`<main>` if present, else the body — PortSwigger returned mostly navigation. Usable, occasionally noisy.
- **Ranking is deterministic and dumb on purpose.** Source weight × section weight × a mild engagement nudge. It is a skeleton, not an editor; that's the design.

## 6. What changes for the client profile

| Area | Change |
|---|---|
| Register | `plain_english`; jargon gets a one-line gloss |
| Section order | business/opportunity radar first, agents and devtools last |
| Local radar | dedicated quota, higher weight, verified municipal URLs, MB government HTML adapter |
| Avoid rules | crime, court, missing persons, animal cruelty, celebrity, sports |
| Sources | keep CBC Manitoba, Steinbach (3 feeds), Sagkeeng; downgrade CBC Politics; cut Global News |
| Voice | short sentences and clean headings — already compatible with a voice agent reading it aloud |
| X | optional, off by default, per-client budget line |

Nothing in the engine changes. That is the point of running it on ourselves first.

## 7. Reproduce it

```bash
cd ~/Work/morning-feed
.venv/bin/mf sources --check          # 46/46 green
.venv/bin/mf ingest                   # ~800 items, one run
.venv/bin/mf digest --on 2026-12-07   # then 08, then 09 (order matters: emitted log)
.venv/bin/mf stats
.venv/bin/pytest                      # 46 tests, no network
```

Artifacts: `editorial/2026-12-0{7,8,9}-morning-feed.md`, `data/digests/*.json`, `data/runs/run-*.json`.

## 8. OpenUI: what we used, what we refused

`mf render` converts a digest into **OpenUI Lang** and writes a static page
(`viewer/feed-<date>.html`). The interesting decision is what we *don't* use:
OpenUI is built for model-generated UI, and this feed doesn't need a model. The
digest is already structured, so the program is generated deterministically —
same input, same program, no latency, no tokens, no invented headlines.

**Verified, not assumed:**

- All three programs validate against the real component library: 0 errors, 0
  unresolved references, 0 orphans (`viewer/tools/validate.mjs`).
- The page renders with 90 buttons and no console errors; the only requests are
  the HTML, the CSS and the bundle, all `file://`.
- "More like this" fires a real action event and is logged locally; "Read" hands
  the URL to the host.

**Things worth knowing before building on it:**

1. **The host supplies the surface.** The components render text for their own
   theme and expect the page to match. Hardcoding a light background produced
   white-on-white. Fixed by using `var(--openui-background)`, so the page
   follows light/dark automatically.
2. **`Card.sources` fetches favicons from `google.com`.** We don't pass it.
3. **`@openuidev/lang-core` ships install-time telemetry** — a random install
   id, a salted project hash, and version info, sent to a Thesys endpoint. It
   honours `OPENUI_TELEMETRY_DISABLED` and `DO_NOT_TRACK`; we install with
   `--ignore-scripts` so it never runs.
4. **`@openuidev/observability-cloud` ships events to Thesys.** Not installed,
   and it should stay uninstalled for a client build.
5. **Their agent skill recommends OpenUI Gateway (their cloud) for inference.**
   We don't use it: no model is needed, and it would move client content to a
   third party.
6. **`@OpenUrl` opens nothing by itself** — the host has to. Easy to ship a page
   whose links are dead.

**Next step for the client:** `@openuidev/channels` can compile the same program
into native Telegram (or WhatsApp) cards, where a button press re-renders the
card from stored state without calling a model. That is the natural home for the
"more/less like this" loop — with a real `MessageStore` rather than the default
`MemoryStore`, and short ids because Telegram callback data is capped at 64
bytes.

**Gap to close:** the page currently shows feed summaries, not the editorial
prose. For the client version the editor should emit a small JSON sidecar
(title, body, why-it-matters, url) so the pretty view shows the human writing.

## 9. Recommendation

**Proceed.** Clone this engine for the client with a new `profile.yaml`, the avoid rules, a local-radar quota, and — when there's time — the Manitoba government HTML adapter. Keep this operator edition as the reference build and the regression test: if a source breaks for him, `--check` here will usually show it first.
