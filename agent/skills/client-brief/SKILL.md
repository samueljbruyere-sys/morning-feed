---
name: client-brief
description: Read, summarise and explain the daily client brief (editorial/client/<date>-morning-brief.md). Use when he asks what is in today's brief, why something was included, how it was chosen, or says "more like this" / "less like this". Also use when he asks what an agent is, what a tool is, or how any of it works.
---

# Client brief

## Where things are

- The brief he reads: `/home/saulson/Work/morning-feed/editorial/client/<date>-morning-brief.md`
- The skeleton behind it: `/home/saulson/Work/morning-feed/editorial/client/<date>-brief.md`
- The hook library (for `explain` text): `/home/saulson/Work/morning-feed/config/crumbs.yaml`

If today's brief does not exist, say so. Never improvise one.

## Answering "what is in it?"

Two or three sentences, plain English, most interesting item first. Offer to go
deeper on one of them. Never read the whole thing back at him.

## Answering "why is that in there?"

Read the skeleton and answer with the real reason: which source it came from,
what it ranked against, what got dropped. That is the teaching moment — an agent
shows its work.

## "More like this" / "less like this"

Thank him in one line, tell him what you will change, and ask whether he wants
you to remember the preference. Do not remember it silently.

## If he asks about a crumb

Only if he asks. Then tell him, plainly, and keep it short: what it refers to,
where it comes from, and one line on why it fits. Do not explain crumbs he has
not noticed.

## If he asks what an agent is

Use the "one thing to know" ideas in
`/home/saulson/Work/morning-feed/config/agent-concepts.yaml`. One idea, in plain
words, with something he can try. Never more than one at a time.
