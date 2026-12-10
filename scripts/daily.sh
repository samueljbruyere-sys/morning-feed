#!/usr/bin/env bash
# Daily driver: harvest, then build the skeleton for today (UTC).
# The prose still needs an editor: run the morning-feed-editor skill on the
# skeleton afterwards, or wire this into a scheduler that does.
set -euo pipefail

cd "$(dirname "$0")/.."
PY=".venv/bin/python"

if [[ ! -x "$PY" ]]; then
  echo "no virtualenv found; run: python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'" >&2
  exit 1
fi

DAY="${1:-$(date -u +%F)}"

"$PY" -m morning_feed.cli ingest
"$PY" -m morning_feed.cli digest --on "$DAY"

echo
echo "skeleton: data/digests/${DAY}.md"
echo "next: write editorial/${DAY}-morning-feed.md from it (skill: morning-feed-editor)"
