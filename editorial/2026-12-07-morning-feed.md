# Morning Feed — 2026-12-07

*Kernel security patches are arriving in bulk from AI-assisted review, Hugging Face wants open models to stop fumbling your tools, and Mozilla is racing a post-quantum deadline.*

## AI Agents & Devtools

**LLM CLI gains reasoning output and arbitrary OpenAI-compatible endpoints** — Simon Willison's Datasette advent post covers the two biggest LLM 0.32 features: reasoning tokens now render as grey text on stderr and are logged for the Python API, and `llm openai endpoint` runs a prompt against any OpenAI-compatible endpoint in one command, with `uvx` meaning no install. His demo pointed it at a local model served by llama-server.
*Why it matters:* "any OpenAI-compatible endpoint" is the seam you'd use to point a local model at your own tooling.
[Source](https://simonwillison.net/2026/Dec/7/llm/)

**A live-transcription web app for Cohere Transcribe 2, built from a phone** — Cohere shipped a full-size (4.32 GB) and a nano (933 MB) speech-to-text model under Apache 2.0, both scoring well on the Hugging Face OpenASR leaderboard. Willison had Claude Opus 5.5 help build a UI that adds live transcription the models don't natively support (it detects pauses and processes chunks), driving the session from his phone over a remote-control setup. Code is at `simonw/cohere-transcribe-ui`.
*Why it matters:* a working local tool in a morning, operated entirely from a phone — the shape of agent work that actually survives contact with a busy week.
[Source](https://simonwillison.net/2026/Dec/7/transcribe-2/)

**Robotics for personalized cell therapy, batch size of one** — Latent Space's 91-minute conversation with Multiply Labs CEO Fred Parietti (MIT robotics PhD). The problem: a tablet line can make five million identical units, but a personalized cell therapy batch is for one patient. He says most of the work can be hand-coded and only the last 5–10% of unusual tasks justify learning from demonstration — hence two arms, wheels, zero legs.
*Why it matters:* the pharma-adjacent item today, and a clean framing of where automation economics break for personalized medicine.
[Source](https://latent.space/p/multiply/)

**Harness adapters: small weight sets that teach a model your tools** — Hugging Face documents community-trained adapters for six harnesses, using Inkling 2 Mini. On Terminal-Bench 2.1 the Pi adapter solved 70.8% of 89 tasks in at least one of three attempts versus 56.2% for the base model (high reasoning effort, one-hour limit per attempt). Roughly 200 runs are published under the `harness-adapter` tag, and Hermes Agent adapters are among them.
*Why it matters:* the same trick applies to the agent stack we're standing on — a model can be adapted to a harness instead of the harness being bent around the model.
[Source](https://huggingface.co/blog/harness-adapters-for-all)

**Ticketing systems as an agent coordination primitive** — Harrison Chase argues the boring legacy ticket queue is a good model for both human-to-agent and agent-to-agent communication, because it already solves evals/specs, long-horizon state and async human-in-the-loop. His framing is simply who creates the tickets and who does them.
*Why it matters:* unglamorous, cheap, and directly relevant to how a companion hands work to scheduled jobs.
[Source](https://www.langchain.com/blog/unreasonable-effectiveness-of-ticketing-systems-for-agents)

## Model Reviews & AI Governance

**How to govern self-improving AI** — An opinion piece in Transformer by James Ginns, Lydia Preston and Malcolm Murray on keeping humans in the loop through recursive self-improvement. The numbers are the interesting part: Anthropic has disclosed models now write more than 80% of code merged into its codebase (low single digits in early 2025) and that 26% of its AI R&D is led by AI; OpenAI reports agent workdays per researcher up elevenfold over five months; METR's independent assessment found Anthropic benchmark scores growing at roughly twice their historical rate since October 2025, mostly attributed to AI-supported R&D.
*Why it matters:* read the figures, not the conclusion — they're the best available public proxies for how fast the loop is closing.
[Source](https://www.transformernews.ai/p/how-to-govern-self-improving-ai)

**RSI's human factors** — Nathan Lambert's counterweight: the industry underrates how much humans matter, and underrates far more how hard it is to arrange large groups of humans into a functioning model-building organization. He points at Meta dismantling the old Llama org to rebuild toward Muse, and xAI as the counterexample of talent turnover without a plan.
*Why it matters:* the sober companion piece to the one above.
[Source](https://www.interconnects.ai/p/rsis-human-factors)

**Import AI 484: a voice-cloning benchmark in 110 languages** — Jack Clark's issue leads with BosonAI's Higgs-Multilingual, an open-source text-to-speech benchmark for voice cloning across 110 languages with reference recordings from 8,000+ speakers; on word error rate, the ranking mostly comes down to language coverage. The issue also covers semi-autonomous AI research and a Google cell LLM.
*Why it matters:* voice cloning quality is now a measurable quantity with an obvious phishing use case — the issue labels that section "Phisher's paradise".
[Source](https://importai.substack.com/p/import-ai-484-semi-autonomous-ai)

## Security Research

**CISA adds an actively exploited Exchange XSS to the KEV catalog** — CVE-2026-145693, an improper neutralization of input during web page generation (cross-site scripting) in Microsoft Exchange Server, added on evidence of active exploitation. Binding Operational Directive 26-04 requires federal agencies to prioritize KEV items on publicly exposed assets and to check whether an attacker was already in before the patch landed.
*Why it matters:* Exchange, unauthenticated, actively exploited. If you expose it, today is the day.
[Source](https://www.cisa.gov/news-events/alerts/2026/12/07/cisa-adds-one-known-exploited-vulnerability-catalog)

**AI-assisted attacker breaches Apereo CAS, takes ~9,000 MFA secrets** — CrowdStrike's Counter Adversary Operations describes a "human guided agentic attack" between October 4 and 9 against a US logistics firm, a multinational insurer and a US insurer, each intrusion faster and more complex than the last. On the third, against a load-balanced three-node cluster, the attacker reverse-engineered a proprietary encryption class in under six minutes using only tools already on the host. Evidence points to a Spring Expression Language injection in Apereo CAS as the initial vector.
*Why it matters:* the "agent as attacker" case, with timings attached.
[Source](https://thehackernews.com/2026/12/ai-assisted-hacker-breaches-apereo-cas.html)

**Weekly recap: Exchange 0-day, iPhone exploit kits, fake MCP servers** — The Hacker News's roundup puts detail on the Exchange bug: CVSS 9.3, an unauthenticated attacker sends a crafted email and script executes when the message is viewed in Outlook on the web. The headline list also includes iPhone exploit kits, AI-powered attacks and fake MCP servers.
*Why it matters:* the fake-MCP-server entry is the one to read if you are wiring agents to third-party tools.
[Source](https://thehackernews.com/2026/12/weekly-recap-exchange-0-day-iphone.html)

## GitHub Radar

All four were created on 2026-12-07.

**sai2fast/zword** — a Rust reverse-engineering engine built for AI agents; decompiles whole binaries and backs every answer with the original bytes. 1,715 stars, 207 forks, six commits.
[Source](https://github.com/sai2fast/zword)

**liebridunin1973/meshmuse** — an AI assistant and MCP bridge for Blender: chat with a local or cloud model that builds objects, materials and lights, and let external AI clients connect. 1,240 stars, 15 forks, no detected language.
[Source](https://github.com/liebridunin1973/meshmuse)

**shengshu-ai/Vidu-S3** — the open-source repository for Vidu S3 (real-time interaction, editing, code-driven gaming). 1,083 stars, 154 forks, Python.
[Source](https://github.com/shengshu-ai/Vidu-S3)

**onuncapca1973/patchmind-free-api-for-blender** — free AI for Blender that edits only what you select: draw a region, pick faces or click an object to retexture, restyle, sculpt or swap it, no API key needed. 713 stars, 7 forks, no detected language.
[Source](https://github.com/onuncapca1973/patchmind-free-api-for-blender)

*Why it matters (all four):* these are one-day-old repos with four-figure star counts. Two of them have star-to-fork ratios and missing language detection that don't look like organic adoption. Treat the numbers as marketing until someone reads the code — a credibility screen belongs on this radar.

## Linux & Desktop

**Dozens of critical and high kernel bugs patched in one day** — Google engineer Lee Jones posted dozens of Linux kernel patches for security bugs at the critical and high thresholds, all uncovered by Google's Sashiko AI code/patch review. Ten of them span NAND drivers (Ingenic, Qualcomm, QPIC, Renesas FLCTL, FSMC, Nuvoton MA35D1).
*Why it matters:* AI-assisted review is now producing kernel security fixes in bulk, which is either excellent news or a comment on how much was hiding.
[Source](https://www.phoronix.com/news/Dozens-Critical-Linux-Patches)

**LLVM starts merging Intel's PISA** — Intel's portable GPU ISA, its answer to NVIDIA's PTX, is landing in LLVM: a programming model and ISA for general-purpose parallel programming aimed at close-to-the-metal performance while staying portable across GPU families.
*Why it matters:* a portable ISA is how you stop rewriting kernels per vendor.
[Source](https://www.phoronix.com/news/LLVM-Begins-Landing-Intel-PISA)

**IceWM 4.2 released** — drag-and-drop support for the scrollbars in the window list, plus assorted improvements. Still the lightest sensible window manager with a taskbar.
*Why it matters:* for the machine that has no business running a compositor.
[Source](https://9to5linux.com/icewm-4-2-lightweight-window-manager-released-with-various-improvements)

**Mozilla fast-tracks post-quantum encryption in Firefox** — 52% of Firefox's secure connections already use post-quantum protection. The NSA has told national security system owners and vendors to switch to post-quantum cryptography now, warning that attackers are stockpiling encrypted data to decrypt later; a joint ONCD/NSA/CISA statement says the latest AI models have solved math problems that were unsolved until now, while adding they see no threat that is both immediate and widespread. Nine companies including Google, Microsoft, OpenAI and Anthropic backed the statement. Mozilla says it hasn't been told what's behind the advisory.
*Why it matters:* the "AI broke some crypto" story is moving from advisory to browser defaults in real time.
[Source](https://feed.itsfoss.com/link/24361/17559683/firefox-post-quantum-nsa-advisory)

**Vino, the open-source DisplayLink driver, is back** — Synaptics forced Mike Lothian to take down his Rust kernel driver for DisplayLink USB docks; it's back on GitHub and he's preparing to challenge their patents himself, with backers and a funding plan for the fight.
*Why it matters:* DisplayLink docks on Linux are a recurring annoyance; this is the driver that removes the out-of-tree module.
[Source](https://feed.itsfoss.com/link/24361/17559560/vino-is-back-exclsuive)

## SE Manitoba Radar (test slice)

**2027 Southeastern Manitoba Festival sees strong interest** — Hundreds of entries came in before the December 1 deadline, and organizers are now scheduling and lining up adjudicators and volunteers for the spring return. Steinbach Arts' Office and Facility Coordinator Myah Klassen is quoted on the logistics.
*Why it matters:* a real, dated local event with volunteer demand — precisely the kind of thing a regional radar exists to surface.
[Source](https://www.steinbachonline.com/articles/2027-southeastern-manitoba-festival-sees-strong-interest-as-organizers-prepare-for-the-competition)

**Lane closure on Main Street in Steinbach** — The right lane in front of Southeast Helping Hands is closed for Christmas hamper deliveries, with three scheduled delivery dates.
*Why it matters:* nothing. Not every signal is an opportunity; sometimes it's a lane closure. Kept here because the slice is small enough that silence would be suspicious.
[Source](https://www.steinbachonline.com/articles/lane-closure-near-south-east-helping-hands)

**Six federal byelections in Ontario, Quebec and Saskatchewan** — CBC frames them as a test of Mark Carney's electoral appeal and Pierre Poilievre's political future, with special coverage from 9:30 p.m. ET.
*Why it matters:* national, not local. Included to show the slice's noise floor.
[Source](https://www.cbc.ca/news/politics/byelections-quebec-saskatchewan-ontario-9.7450269?cmp=rss)

## Quiet today

- **X Radar** — nothing, by design. There is no free API tier; the source is disabled and the cost question goes in the dry-run report.
- **27 sources had nothing on this date**, including CBC Manitoba, Sagkeeng, OpenAI News, Hacker News and The Register. This is a backfilled date: most feeds only carry recent items, so the silence is an artifact of the archive window rather than a verdict on the sources.

## Housekeeping

- Funnel: 52 candidates → 27 selected. 2 duplicates collapsed, 22 items dropped by the per-source cap (Simon Willison alone filed five posts that day), 0 dropped by the avoid list.
- No source failures on the ingest that produced this issue.
- Ranking is source weight × section weight with a mild engagement nudge; it is deterministic, so the same inputs always produce the same issue.
- Undated items: none.
