#!/usr/bin/env bash
# Boots an iPhone simulator, installs the app and runs the Maestro test.
# Screenshots and reports go to $BITRISE_DEPLOY_DIR, which Bitrise saves with the build.
set -euo pipefail
export MAESTRO_CLI_NO_ANALYTICS=1
root=$(pwd)
out=${BITRISE_DEPLOY_DIR:-$root/artifacts}
mkdir -p "$out"

if ! command -v maestro >/dev/null; then
  curl -fsSL "https://get.maestro.mobile.dev" | bash
  export PATH="$PATH:$HOME/.maestro/bin"
fi

# Prefer a Pro iPhone, so the screenshots look like a current phone.
udid=$(xcrun simctl list devices available -j | jq -r '[.devices | to_entries[] | select(.key | contains("iOS")) | .value[] | select(.name | startswith("iPhone"))] | (map(select(.name | test("^iPhone [0-9]+ Pro$"))) | last) // last | .udid // empty')
[ -n "$udid" ] || { echo "No iPhone simulator found"; exit 1; }
xcrun simctl boot "$udid" || true
xcrun simctl bootstatus "$udid"
xcrun simctl install "$udid" "$root/app/build/ios/iphonesimulator/Runner.app"

work=$(mktemp -d) && cd "$work"
status=0
maestro --device "$udid" test -e APP_ID=com.example.compassApp \
  --format junit --output report.xml --debug-output debug \
  "$root/app/.maestro/book_trip.yaml" || status=$?

# Maestro may save screenshots here or in its own folder.
find "$work" "$HOME/.maestro" -name '0[1-6]-*.png' -exec cp {} "$out/" \; 2>/dev/null || true
xcrun simctl io "$udid" screenshot "$out/final-screen.png" || true
(zip -qr "$out/maestro-debug.zip" debug) || true
if [ -f report.xml ]; then
  cp report.xml "$out/"
  if [ -n "${BITRISE_TEST_RESULT_DIR:-}" ]; then
    mkdir -p "$BITRISE_TEST_RESULT_DIR/maestro"
    cp report.xml "$BITRISE_TEST_RESULT_DIR/maestro/"
    echo '{"test-name":"Book a trip on iPhone"}' > "$BITRISE_TEST_RESULT_DIR/maestro/test-info.json"
  fi
fi
ls -la "$out"
exit $status
