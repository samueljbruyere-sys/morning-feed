#!/usr/bin/env bash
# Install OpenUI's prebuilt browser bundle and vendor it for offline rendering.
#
# --ignore-scripts is deliberate: @openuidev/lang-core ships a postinstall
# that sends install telemetry (a random install id, a salted project hash and
# version info) to a Thesys endpoint. We do not want that running on a machine
# that will host a client's feed, so the script stays blocked.
set -euo pipefail

cd "$(dirname "$0")/../viewer"

export OPENUI_TELEMETRY_DISABLED=1
export DO_NOT_TRACK=1

npm install --no-audit --no-fund --ignore-scripts

mkdir -p vendor
cp node_modules/@openuidev/browser-bundle/dist/openui-bundle.min.js vendor/
cp node_modules/@openuidev/browser-bundle/dist/openui-styles.css vendor/

echo
echo "vendored:"
ls -lh vendor
