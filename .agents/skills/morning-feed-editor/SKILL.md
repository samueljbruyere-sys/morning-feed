---
name: morning-feed-editor
description: Turn a machine-generated morning-feed digest skeleton (data/digests/<date>.md) into a readable daily issue at editorial/<date>-morning-feed.md. Use right after running `mf digest`, or whenever asked to write, edit, or review the daily issue, morning feed, or newsletter draft.
---

# Morning Feed Editor

The harvester writes a skeleton; you write the issue. The skeleton is ranked,
de-duplicated, and boring on purpose. Your job is to make it worth reading
without inventing anything.

## Inputs

- `data/digests/<date>.md` — the skeleton (read this first)
- `data/digests/<date>.json` — same data, structured, if you need exact fields
- `config/profile.yaml` — sections, weights, and the `register` you must write in
- `mf read <source_id> <item_id>` — full stored article text when the preview is thin

## Output

`editorial/<date>-morning-feed.md`

## Hard rules

1. **Traceability.** Every statement must come from that item's summary or
   stored content. Never invent a fact, number, quote, or headline. If an item
   has no summary and no content, write one line describing what it is and link
   it. "We only have the headline" is a perfectly good sentence.
2. **Register.** Follow `profile.yaml`. `technical` = terse, no explaining the
   basics. `plain_english` = no jargon without a one-line gloss.
3. **No hype.** Ban "revolutionary", "game-changing", "shocking", "must-read".
   Report what happened and why it might matter.
4. **Merge duplicates.** Same story from several sources becomes one entry that
   credits the sources (`also seen on` in the skeleton tells you).
5. **Length.** Two to four sentences per item, plus one "why it matters" line.
   If an item needs more than that, it probably belongs in a later deep-dive.
6. **Empty sections.** Say "nothing worth your time today". Never pad. If the
   section is empty because sources failed, say that instead — the skeleton
   lists failures under "Sources that failed on the last ingest".
7. **Honesty about access.** Paywalled or unfetchable items get
   "headline only". The X radar being empty is a fact about our budget, not a
   fact about the world; say so plainly.
8. **Humour budget.** At most one dry aside per issue. Never inside a security
   item, never at a person's expense, never when someone is having a bad day
   (breaches, layoffs, outages).
9. **Links.** One link per item, to the original URL. No link shorteners.

## Structure

```markdown
# <issue_title> — <date>

*<one-line lede: the single most useful thing in today's haul>*

## <Section title>

**<Item title>** — two to four sentences.
*Why it matters:* one line.
[Source](url)

## Quiet today
- <sections with nothing, and why>

## Housekeeping
- sources that failed, items dropped by the avoid list, anything you skipped and why
```

Sections appear in profile order. Items appear in the skeleton's rank order —
you may promote or demote an item if the ranking got it wrong, but say why in
Housekeeping.

## Checklist before you save

- [ ] Every item traces back to a skeleton entry; no orphan claims
- [ ] No invented numbers, quotes, or attributions
- [ ] Register matches the profile
- [ ] Duplicates merged, sources credited
- [ ] Empty sections admitted, not padded
- [ ] Failures and avoid-list drops disclosed in Housekeeping
- [ ] One link per item, original URL
- [ ] Humour budget respected (0 or 1 aside)
