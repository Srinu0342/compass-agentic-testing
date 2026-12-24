#!/usr/bin/env bash
# Runs the Flutter integration tests on an iPhone simulator.
set -euo pipefail
root=$(pwd)
out=${BITRISE_DEPLOY_DIR:-$root/artifacts}
mkdir -p "$out"
udid=$(bash "$root/.bitrise/boot-iphone.sh")
cd app
flutter test integration_test/app_local_data_test.dart -d "$udid" --reporter expanded 2>&1 | tee "$out/integration-tests.txt"
