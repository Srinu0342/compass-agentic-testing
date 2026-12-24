#!/usr/bin/env bash
# Boots an iPhone simulator and prints its id. Prefers a Pro iPhone, so screenshots look current.
set -euo pipefail
udid=$(xcrun simctl list devices available -j | jq -r '[.devices | to_entries[] | select(.key | contains("iOS")) | .value[] | select(.name | startswith("iPhone"))] | (map(select(.name | test("^iPhone [0-9]+ Pro$"))) | last) // last | .udid // empty')
[ -n "$udid" ] || { echo "No iPhone simulator found" >&2; exit 1; }
xcrun simctl boot "$udid" >&2 || true
xcrun simctl bootstatus "$udid" >&2
echo "$udid"
