"""A small, strictly optional sense of humour.

Disable with `--serious` or MF_SERIOUS=1. The jokes live here so that the
rest of the codebase can stay boring, which is how you want your data
pipeline to feel at 7am.
"""

from __future__ import annotations

import os
import random

QUIPS: dict[str, list[str]] = {
    "ingest_ok": [
        "Harvest complete. The feeds have been fed.",
        "All sources survived. Suspicious, but I'll take it.",
        "Ingest done. Nothing caught fire, which is the bar.",
        "Fresh data acquired. No cookies were harmed.",
    ],
    "ingest_partial": [
        "Some feeds ghosted us. Classic.",
        "Mostly fine. A few sources are having a day.",
        "Partial harvest: the internet is being the internet.",
    ],
    "ingest_empty": [
        "Nothing new. Either the world ended or it's a quiet Tuesday.",
        "Zero new items. The feeds are napping.",
    ],
    "digest": [
        "Skeleton written. Now somebody talk to it like a human.",
        "Digest ready. Raw, ranked, and waiting for an editor.",
        "Skeleton done. Prose is somebody else's job.",
    ],
    "digest_empty": [
        "No items for that date. A digest of nothing, which is at least honest.",
        "Empty issue. Silence is also data.",
    ],
    "render": [
        "Page rendered. It opens offline, phones home to nobody, and looks like you tried.",
        "Rendered. No CDN, no telemetry, no regrets.",
    ],
    "check_ok": [
        "Everything checks out. Enjoy it while it lasts.",
        "All feeds alive. Mark the calendar.",
    ],
    "check_partial": [
        "Some feeds are dead, some are fine. Nature is healing.",
        "Mixed results, as tradition demands.",
    ],
    "unknown": [
        "I have no joke for this situation.",
    ],
}


def serious() -> bool:
    return os.environ.get("MF_SERIOUS", "").strip().lower() in {"1", "true", "yes", "on"}


def quip(kind: str) -> str:
    if serious():
        return ""
    options = QUIPS.get(kind) or QUIPS["unknown"]
    return random.choice(options)
