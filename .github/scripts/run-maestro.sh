#!/usr/bin/env bash
# Installs the app on the running emulator and runs the Maestro test.
# Screenshots and reports go to ./artifacts.
set -euo pipefail
export MAESTRO_CLI_NO_ANALYTICS=1
root=$(pwd)
mkdir -p artifacts/screenshots && cd artifacts
adb install -r "$root/app/build/app/outputs/flutter-apk/app-debug.apk"
touch .started
status=0
maestro test -e APP_ID=com.example.compass_app --format junit --output report.xml --debug-output debug \
  "$root/app/.maestro/book_trip.yaml" || status=$?
# Record what was on screen at the end, to explain a failure.
adb exec-out screencap -p > screenshots/final-screen.png || true
adb shell dumpsys window | grep -E 'mCurrentFocus|mFocusedApp' > final-window.txt || true
adb logcat -d > logcat.txt || true
# Maestro may save screenshots in a hidden folder, which the upload step skips.
find "$root" "$HOME/.maestro" -name '*.png' -newer .started \
  -not -path '*/build/*' -not -path '*/screenshots/*' \
  -exec cp {} screenshots/ \; 2>/dev/null || true
echo "Screenshots saved:" && ls -la screenshots
exit $status
