# Client prototype — what was built tonight

A working slice, not a product. The point is that it can be shown and
discussed tomorrow, and that nothing in it decides anything on his behalf.

## What runs right now

**1. The brief (feed → page)**

```bash
.venv/bin/mf digest --on 2026-12-09          # harvest → ranked skeleton
.venv/bin/mf brief  --on 2026-12-09          # his cut: 8 items, boxes, one crumb
.venv/bin/mf render --on 2026-12-09 --brief  # offline page: viewer/brief-2026-12-09.html
```

The page makes no network requests, contains no crumb, and says plainly what
was checked, what was kept and what was dropped.

**2. The agent (Hermes, isolated profile `client`)**

```bash
cd agent
client -z "Hi, what is this?"          # alias for: hermes -p client
./verify-lockdown.sh client            # must print OK
```

Persona lives in the profile's `SOUL.md`; working rules in `agent/AGENTS.md`;
one skill (`client-brief`); memory seeded empty with the questions as
placeholders.

**3. The onboarding page** — `viewer/onboarding.html`. Five questions, saved in
the browser only, exportable as JSON. Nothing is uploaded.

## What is deliberately not in it

- **No delivery to his phone.** No bot token is attached to the client profile;
  the gateway is running but has nothing to route.
- **No voice, no Arabic, no local radar.** All three are `unknown` in
  `config/client-profile.yaml`, and unknown means off.
- **No VPS deployment.** Everything here is local.
- **No memory.** Empty until he says what to keep.
- **No human-written issue yet.** The skeleton exists; the plain-English issue
  has not been written.

## Guardrails that are actually enforced

| Guardrail | How it is enforced |
|---|---|
| Tool lockdown | `agent/verify-lockdown.sh` reads the profile config; negative control against the default profile passes |
| Crumb never shown | tested: the crumb is in the payload, absent from the rendered program |
| Unknowns stay unknown | tested: sections he has not asked for are dropped, and the skeleton says so |
| Memory is consent-only | persona rule plus empty seeds; nothing written until he asks |
| No voice cloning | persona rule; not built |
| No guilt | one of the three boxes is a no-guilt line; the skill forbids streaks |

## Known gaps, stated plainly

1. **One run did not pick up the client profile.** It used the default identity
   and claimed tools it should not have had. Cause unknown — possibly gateway
   routing. Mitigation: run `verify-lockdown.sh` and a capability probe before
   any handover, and do not trust the agent's own description of its tools.
2. **The agent overstates its tools.** In one test it claimed a browser it did
   not have. A rule was added ("never guess your own tools"), but expect it
   occasionally and verify.
3. **Absolute paths.** `agent/` files point at `/home/saulson/Work/morning-feed`;
   the VPS will need them adjusted.
4. **No feedback loop yet.** The page's buttons log to `localStorage` only.
5. **Summaries are still technical.** The skeleton is ready; the plain-English
   writing has not happened.

## How to demo it tomorrow

- Open the page on a phone: it is the artefact, not a slide.
- Let him fill in the onboarding page on the spot — that is the real data.
- Run the agent for two or three questions, not a tour.
- Do not mention the crumbs, and do not mention the Arabic surprise.

## What to bring back

His own words for: what he wants it to do · what he has already tried · read or
talk · something it should never do · what he is curious about · what he reads
or watches · the last thing that made him laugh · what is worth knowing around
here that never makes the news · whether he would show it to anybody.

Then the profile stops being a guess and starts being his.
