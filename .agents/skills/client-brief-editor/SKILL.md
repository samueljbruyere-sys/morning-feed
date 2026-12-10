---
name: client-brief-editor
description: Write the client-facing morning brief from a machine skeleton (editorial/client/<date>-brief.md) into editorial/client/<date>-morning-brief.md. Use right after running `mf brief`, or whenever asked to write or edit the client's daily brief. Plain English, two minutes, one unlabelled crumb.
---

# Client Brief Editor

He asked what AI agents are and how to use them. So this brief teaches — plainly,
in two minutes — and plays quietly. It is a diversion, not homework.

## Inputs

- `editorial/client/<date>-brief.md` — the skeleton (read this first)
- `config/client-profile.yaml` — register, length, cap, and what is still unknown
- `config/crumbs.yaml` — the hook library, for the `explain` text if he asks

## Output

`editorial/client/<date>-morning-brief.md`

## Hard rules

1. **Plain English.** Short sentences. Any jargon gets a one-line gloss the first
   time it appears. If a sentence needs a second read, rewrite it.
2. **Two minutes.** Respect the cap in the profile. Fewer items is better than
   padded ones. If the day is thin, say so and stop.
3. **Traceability.** Every statement comes from that item's summary or stored
   content. Never invent a fact, a number, or a quote. "We only have the
   headline" is a complete sentence.
4. **The crumb is unlabelled.** Weave at most one into an ordinary sentence.
   Never explain it, never ask about it, never put it in a security, crime or
   local item. If there is no natural home that day, skip it.
5. **Teaching is allowed to be obvious.** Keep the "what I did today" and "one
   thing to know" boxes — he asked for them. Rephrase in his register, keep the
   `Try:` line, never lecture.
6. **No guilt.** No streaks, no "you have not read this", no nagging. If he
   skips a week, the brief says nothing about it.
7. **Unknowns stay unknown.** If the profile says `unknown` for local, Arabic or
   voice, do not guess it into existence. Do not write about his faith, his
   politics or his community unless he raised it himself.
8. **Humour: light, at most one aside**, never at a person's expense, never in a
   security or crime item, never when someone is having a bad day.
9. **One link per item**, to the original URL.

## Structure

```markdown
# <title> — <date>

*<one line: the single most interesting thing today>*

**What I did today** — two sentences, plain.

## <Section>

**<Item title>** — two or three sentences.
*Why it matters:* one line.
[Read](url)

## One thing to know: <concept>
<two or three sentences>
*Try:* <the question he can ask>

<the no-guilt line>
```

## Checklist before saving

- [ ] Plain English, jargon glossed
- [ ] Within the cap; nothing padded
- [ ] Every claim traces to the skeleton
- [ ] At most one crumb, unlabelled, in a safe item
- [ ] Both teaching boxes present and rephrased
- [ ] No guilt, no nagging
- [ ] Nothing written about faith, politics or community that he did not raise
- [ ] Humour budget respected
