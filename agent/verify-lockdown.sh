#!/usr/bin/env bash
# Verify the client Hermes profile is actually locked down.
#
# Do not trust the agent's own description of its tools — during testing it
# claimed a browser it did not have. This checks the profile configuration,
# which is the source of truth.
#
# Usage: ./verify-lockdown.sh [profile]     (default: client)
set -euo pipefail

PROFILE="${1:-client}"

MUST_BE_OFF="terminal file code_execution browser computer_use delegation cronjob image_gen vision tts stt connections mobile_device"
MUST_BE_ON="web memory skills clarify session_search"

enabled="$(hermes -p "$PROFILE" tools list 2>/dev/null | grep '✓ enabled' | awk '{print $3}' || true)"
if [ -z "$enabled" ]; then
  echo "FAIL: could not read toolsets for profile '$PROFILE' (is it created?)"
  exit 2
fi

fail=0
for tool in $MUST_BE_OFF; do
  if grep -qx "$tool" <<<"$enabled"; then
    echo "FAIL: '$tool' is enabled but should not be"
    fail=1
  fi
done

for tool in $MUST_BE_ON; do
  if ! grep -qx "$tool" <<<"$enabled"; then
    echo "FAIL: '$tool' is missing"
    fail=1
  fi
done

if [ -f "$HOME/.hermes/profiles/$PROFILE/SOUL.md" ]; then
  if grep -q "You are Hermes Agent, built by Nous Research" "$HOME/.hermes/profiles/$PROFILE/SOUL.md"; then
    echo "FAIL: the profile still has the default persona, not ours"
    fail=1
  fi
else
  echo "FAIL: no SOUL.md in the profile"
  fail=1
fi

if [ "$fail" -eq 0 ]; then
  echo "OK: profile '$PROFILE' is locked down"
  echo "    enabled: $(tr '\n' ' ' <<<"$enabled")"
fi
exit "$fail"
