#!/usr/bin/env bash
# Installs the app on the running emulator and runs the Maestro test.
# Screenshots and reports go to ./artifacts.
set -euo pipefail
root=$(pwd)
mkdir -p artifacts && cd artifacts
adb install -r "$root/app/build/app/outputs/flutter-apk/app-debug.apk"
status=0
maestro test --format junit --output report.xml --debug-output debug \
  "$root/app/.maestro/book_trip.yaml" || status=$?
adb logcat -d > logcat.txt || true
exit $status
