# Morning Feed — 2026-12-09

*Google ships a work agent to every Workspace tenant, Microsoft patches 1,300 flaws and then patches the patch, and the Bank of Canada raises rates — the one item in today's local slice that moves the numbers a business actually watches.*

## AI Agents & Devtools

**OpenCode v2.5.0 pools remote MCP connections** — Remote MCP servers now share a single connection across all open directories instead of opening one per directory, which with many directories open had been adding up to hundreds of connections. Opt out per server with `pool: false`. The release also adds Copilot Auto tiers (Efficiency, Balance and others).
*Why it matters:* connection counts are how an agent quietly exhausts a machine; this is the fix you only notice when it's missing.
[Source](https://github.com/anomalyco/opencode/releases/tag/v2.5.0)

**Datasette 1.0a48** — A new table filter form with autocomplete against foreign keys and common values, a much improved UI for creating restricted API tokens, and trusted stored queries for users holding the `trust-query` permission.
*Why it matters:* the restricted-token UI is the piece that makes "give the agent a key" safe enough to actually do.
[Source](https://simonwillison.net/2026/Dec/9/datasette/)

**dbshare.town publishes SQLite databases over AT Protocol** — Alex Garcia's platform stores public SQLite databases on Bluesky's distributed social protocol. AT Protocol is mostly used for posts, images and video, but the underlying Personal Data Server mechanism can host other file types, and the protocol explicitly supports experimentation with formats.
*Why it matters:* a social protocol becoming a general-purpose data host is the kind of quiet infrastructure shift worth watching.
[Source](https://simonwillison.net/2026/Dec/9/dbshare-town/)

**Nano Banana 3: editability is all you need** — Latent Space's 36-minute read on DeepMind's image model refresh, which landed less than a day earlier and is already, per the post, its second most popular launch ever after Argon. The thesis is that editable layers delivered through plain chat remove the skill and UI barrier that kept image models out of real workflows — which is bad news for Adobe.
*Why it matters:* the interesting claim isn't image quality, it's that the interface disappeared.
[Source](https://latent.space/p/ainews-nano-banana-3-editability-is-all-you-need/)

**recall-eval: a benchmark for agent memory** — Hugging Face's framing is blunt: "coding agents are goldfish, and memory tools keep them consistent between sessions." To improve their own memory tool, funes, they needed a benchmark; LongMemEval didn't fit because it is built from chat histories while a coding agent's sessions are mostly tool calls and tool results. So they built `huggingface/recall-eval`, a dataset for measuring how well memory tools find answers in real coding-agent transcripts, with standard session traces in Parquet and message-level detail.
*Why it matters:* if we build long-term memory for a companion, this is the closest thing to a yardstick — and it warns you that chat-shaped memory tests don't transfer.
[Source](https://huggingface.co/blog/recall-eval)

**Google rolls the Gemini agent out globally, adds "Minis"** — The work-focused agent can accomplish tasks inside Google Workspace products and other connected services such as Slack, and runs in the cloud. Alongside it, people can create specialized "Minis" — customizable, avatar-equipped coworker agents for individual or team use and recurring tasks. Axios notes that not all of the agent's intelligence will come from Google.
*Why it matters:* this is the shape of the competition for the client: a hosted agent that already lives where the client's email and documents live.
[Source](https://www.theverge.com/tech/1052532/google-gemini-ai-agent-work-minis)

## Model Reviews & AI Governance

**Congress nears enabling AI mass surveillance** — James Ball in Transformer: the lame-duck Congress may enable large-scale AI-powered domestic surveillance of Americans for at least 18 months, via a reauthorization of FISA Section 702 slipped with little oversight into one of the megabills the House and Senate are negotiating. His argument is that even a straightforward reauthorization of existing collection rules becomes far more dangerous as AI capabilities advance.
*Why it matters:* the surveillance question is no longer hypothetical — it's a drafting question about a bill that may pass with almost no debate.
[Source](https://www.transformernews.ai/p/congress-is-on-the-verge-of-enabling-fisa-702)

**NIST drafts an updated "Super Intelligence" risk management framework** — The draft is out for public comment.
*Why it matters:* whatever NIST calls it, this is the document procurement departments will cite in two years.
[Source](https://www.nist.gov/news-events/news/2026/12/nist-drafts-updated-super-intelligence-risk-management-framework-seeks)

## Security Research

**Microsoft patches 1,300+ flaws, warns of an unpatched Exchange bug** — Krebs reports the second-largest Patch Tuesday ever for Redmond, alongside a warning that attackers are exploiting a critical, as-yet unpatched flaw in Outlook Web Access to read or send email from vulnerable Exchange Server mailboxes.
*Why it matters:* patch the 1,300, then read the Exchange warning twice — the interesting part is the bug that has no fix.
[Source](https://krebsonsecurity.com/2026/12/microsoft-patches-1300-flaws-warns-of-exchange-zero-day/)

**NemesIIS: the path to RCE in Microsoft IIS** — SL Cyber held back the technical details to give defenders time to implement mitigations. A research article with a proof of concept from VulnCheck was released, and GreyNoise recorded in-the-wild exploitation as of 23:24:59 UTC, so the team published the full writeup.
*Why it matters:* the responsible-disclosure clock ran out in public, which is the normal way these things become urgent.
[Source](https://www.slcyber.io/research/nemesiis-writeup)

**Microsoft issues a hotpatch for a hotpatch** — An October certificate update left some Windows Server 2025 systems without December's RCE fix, so a second hotpatch shipped the same day as the first.
*Why it matters:* hotpatching trades reboot-free convenience for a dependency chain you have to trust; today that chain needed its own patch.
[Source](https://www.theregister.com/on-prem/2026/12/09/microsoft-issues-a-hotpatch-for-a-hotpatch-on-the-same-day/5315494)

**textGrain: entropy-calibrated watermarking for model text** — An arXiv paper introducing an unbiased watermarking method that balances detection power against generation diversity through a continuously adjustable budget, addressing the central tension of detecting model-generated text without degrading quality.
*Why it matters:* watermarking is the technical answer to "was this written by a machine" — and its limits are a policy problem in disguise.
[Source](https://arxiv.org/abs/2612.12290)

**flowlint: auditing intrusion-detection datasets from the feature table alone** — Intrusion detection research leans on a few public flow datasets, most produced by some version of CICFlowMeter. The extractor's version and settings are rarely stated, yet each version's faults change what the columns mean — and if a fault's rows follow the labels, a classifier can learn how the traffic was captured rather than what it was.
*Why it matters:* a neat, uncomfortable result: some published detection accuracy may be measuring the dataset's bugs.
[Source](https://arxiv.org/abs/2612.12931)

**"What is your personal infosec setup?"** — A Lobsters discussion thread (18 comments) prompted by recent breaches. The top reply takes the "I'm not an interesting target" line; the reply beneath it pushes back that most people aren't interesting targets but are useful as stepping stones.
*Why it matters:* not news, but a decent temperature check on what practitioners actually do at home.
[Source](https://lobste.rs/s/l9iu1f/what_is_your_personal_infosec_setup)

## GitHub Radar

**tiann/iDroid** — Created 2026-12-09. No description, website or topics provided. 595 stars, 166 forks, 55 commits, and a directory layout (`app`, `fw`, `gpu`, `guest`, `kernel`, `spikes`) that suggests something Android-adjacent.
[Source](https://github.com/tiann/iDroid)

*Why it matters:* the radar produced exactly one item today, and this one has no description at all — which is either a genuinely interesting project or a coin flip. A radar that can't tell you which is a radar that needs a second signal (commit velocity, contributor count, a README that says something).

## Linux & Desktop

**Mesa 26.3.2 arrives with dozens of driver fixes** — A point release of stable back-ported fixes for the OpenGL and Vulkan drivers, coming in just under a week late. Intel activity is the notable part: fixes to the ANV Vulkan driver and the new Jay shader compiler, plus a large number of fixes to the D3D12 and other Microsoft-derived code in Mesa, alongside the usual Radeon work.
*Why it matters:* if you run a Wayland desktop on Intel graphics, this is the release you were waiting on.
[Source](https://www.phoronix.com/news/Mesa-26.3.2-Released)

**CachyOS vs Fedora 45 vs Ubuntu 26.10 on the GMKtec EVO-X2** — Phoronix put three distributions on a Ryzen AI Max+ Strix Halo mini PC. To little surprise, the Arch-based CachyOS squeezed additional performance out of the machine.
*Why it matters:* useful if you're shopping small hardware for an always-on box — the distro choice is measurable, not taste.
[Source](https://www.phoronix.com/review/gmktec-linux-distros)

**Teaching KMS to read the state the firmware already set** — Almost every Linux display driver discards whatever the firmware configured and starts again from scratch, which is why the screen flickers when Linux takes over a splash screen. Making kernel mode-setting read that state instead sounds simple; it took a year of groundwork touching nearly every DRM driver in the tree. The read-out support is under review, with `tidss` as its first user.
*Why it matters:* one less flicker at boot, and a good story about what "simple" changes actually cost in a kernel.
[Source](https://www.mripard.dev/2026/12/09/drm-state-readout.html)

**Microsoft's PC gaming repair job** — The Verge's read: 2026 hasn't been the year of the Linux desktop, but it has been the year PC gamers' frustrations boiled over enough to consider alternatives, and Microsoft has been gradually improving the OS in response to a promise made earlier this year.
*Why it matters:* the honest framing of the Linux desktop's progress — the competition is improving because people are leaving.
[Source](https://www.theverge.com/tech/1052717/microsoft-windows-pc-gaming-improvements-2027)

**This elevator is headed for a kernel panic** — The Register's offbeat column, filed under BORK!BORK!BORK!, about a lift whose screen is showing a boot problem instead of adverts.
*Why it matters:* none. Included because a feed that never tells you about the small absurdities isn't a feed you read.
[Source](https://www.theregister.com/offbeat/2026/12/09/this-elevator-is-headed-for-a-kernel-panic/5315064)

## SE Manitoba Radar (test slice)

**Bank of Canada raises its key rate to 2.75%** — A quarter-point hike, the second in a row, with Governor Tiff Macklem taking questions. Higher energy costs and trade restrictions are expected to pressure consumer prices in coming months.
*Why it matters:* the only genuinely business-relevant item in today's slice, and it came from the low-weight national politics feed rather than a local one. Borrowing costs and input prices are the story a small local operator actually feels.
[Source](https://www.cbc.ca/news/business/livestory/interest-rates-announcement-benchmark-bank-tiff-macklem-9.7453822?cmp=rss)

**RCMP Checkstop campaign across Manitoba** — The annual festive-season campaign is underway, with increased RCMP presence on roads and a reminder to drive sober; Cpl. Melanie Roussel is the media contact.
*Why it matters:* seasonal, predictable, and the kind of item a local business with drivers or deliveries should see once, not never.
[Source](https://www.steinbachonline.com/articles/rcmp-checkstop-campaign-underway-across-manitoba-)

**Ice safety warning for southeastern Manitoba** — With ice conditions across the region remaining poor, a Lifesaving Society Manitoba instructor (Greg Szocs) is urging residents to stay off lakes and waterways until conditions improve.
*Why it matters:* regional, practical, and the sort of thing that matters to anyone whose business or hobby depends on the river in January.
[Source](https://www.steinbachonline.com/articles/lifesaving-society-manitoba-shares-winter-ice-safety-advice)

**Winnipeg animal cruelty charge** — A 30-year-old man was arrested and charged six months after multiple cats were shot at a home in central Winnipeg; a pellet gun was seized, and police worked with Winnipeg Humane Society animal protection officers. The article carries a content warning for details of animal abuse.
*Why it matters:* not a business signal, and it should not appear in a client issue. Kept to show what the slice sweeps up.
[Source](https://www.cbc.ca/news/canada/manitoba/animal-cruelty-charges-cats-shot-winnipeg-9.7453924?cmp=rss)

**Seven-year sentence in fatal Highway 26 crash** — James Lorne Bayley Hilton was sentenced for impaired driving causing the death of Kellie Verwey, 28, in a three-vehicle crash near Portage la Prairie in January 2025; he had been driving a stolen vehicle under the influence of methamphetamine.
*Why it matters:* same category as above. A client profile needs avoid rules for crime and court items, or the radar will read like a police blotter.
[Source](https://www.cbc.ca/news/canada/manitoba/kellie-verwey-james-lorne-bayley-hilton-sentencing-9.7453895?cmp=rss)

## General Tech/AI

**Anneal: formal verification for Rust in Lean 4** — Google's `anneal` project, 2.3k stars and 1,120 commits on the day it hit the Hacker News front page (594 points), aims to let Rust programs be verified in Lean 4.
*Why it matters:* the HN crowd's favourite genre — a serious attempt to make correctness proofs ordinary.
[Source](https://github.com/google/anneal)

**Kodak returns to microfilm** — Kodak announced a return to microfilm manufacturing, citing demand for secure, cyber-attack-proof archiving as organizations adopt hybrid strategies pairing analog and digital storage. The target customers are government agencies, universities and libraries.
*Why it matters:* the most robust backup medium in this issue is a 19th-century one, and it's being sold as a security product.
[Source](https://www.kodak.com/en/company/press-release/kodak-revives-microfilm-for-long-term-records-preservation/)

**Deriving transducers** — Joseph Junker walks from a small data-transformation toolkit to transducers by iteratively refining the design, rather than starting from Rich Hickey's 2014 Clojure formulation as a generalization of `reduce`.
*Why it matters:* a good piece of writing for a quiet morning; the destination is familiar, the route is the point.
[Source](https://jnkr.tech/blog/deriving-transducers)

**Scientists tell the EPA that climate impacts on health are clear** — A review calls emissions an "indisputable danger to human health," following the EPA's decision earlier this year to rescind its 2009 endangerment finding, which had treated greenhouse gas emissions as air pollution under the Clean Air Act.
*Why it matters:* health-policy item, and the reason it lands in a tech feed is that the fight is now over the underlying finding rather than the science.
[Source](https://arstechnica.com/science/2026/12/chiding-epa-scientists-say-its-clear-climate-change-impacts-health/)

## Quiet today

- **X Radar** — nothing, by design.
- **19 sources had nothing on this date**, including OpenAI News, CISA advisories, PortSwigger Research, and the Steinbach ag and community feeds. Sagkeeng did publish on December 8 — an HR Manager posting for the Health Centre — which didn't make the cut. Its feed is mostly employment and governance notices: a useful local signal, but a quiet one.

## Housekeeping

- Funnel: 169 candidates → 30 selected. No duplicates collapsed, 58 dropped by the per-source cap, 1 dropped by the total cap, 0 by the avoid list.
- No source failures on the ingest behind this issue.
- The local slice had 22 more candidates today that never reached the page, including a Manitoba Municipal Administrators warning about CAO turnover, Parks Canada belt-tightening at Riding Mountain, and a Steinbach "12 Days of Giving" drive. The global cap trims by score and the local section's weight is low, so a client whose radar is the point needs a dedicated quota rather than a fight with agent news for slots. The national Global News feed contributed mostly noise (celebrity, sports) and should be cut or filtered.
- The GitHub radar produced a single item today; the fresh-agent-repos query returned nothing for this date.
- Undated items: none.
