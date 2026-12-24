#!/usr/bin/env bash
# Runs the exploratory Maestro flows that the QA agent sent with this build.
#
# QA_FLOWS holds a base64 .tar.gz of .yaml files. They are never stored in the repo.
# A flow that stops early is information for QA, not a failed build,
# so this only fails when the flows couldn't run at all.
set -euo pipefail
export MAESTRO_CLI_NO_ANALYTICS=1
root=$(pwd)
out=${BITRISE_DEPLOY_DIR:-$root/artifacts}
mkdir -p "$out"
[ -n "${QA_FLOWS:-}" ] || { echo "No flows were sent. Start this workflow with bitrise.py run."; exit 1; }

work=$(mktemp -d)
cp "$root"/app/.maestro/* "$work/"
mkdir "$work/qa"
printf '%s' "$QA_FLOWS" | base64 --decode | tar -xzf - -C "$work/qa"
ls "$work"/qa/*.yaml

if ! command -v maestro >/dev/null; then
  curl -fsSL "https://get.maestro.mobile.dev" | bash
  export PATH="$PATH:$HOME/.maestro/bin"
fi

udid=$(bash "$root/.bitrise/boot-iphone.sh")
xcrun simctl install "$udid" "$root/app/build/ios/iphonesimulator/Runner.app"
xcrun simctl list devices | grep "$udid" | sed -E 's/ \(.*//; s/^ +//' > "$out/device.txt"

# Stops a recording cleanly, so the video is playable, but never waits more than 15 seconds.
stop_video() {
  kill -INT "$1" 2>/dev/null || true
  for _ in $(seq 1 30); do kill -0 "$1" 2>/dev/null || return 0; sleep 0.5; done
  kill -KILL "$1" 2>/dev/null || true
}

# Without this, background jobs ignore the signal that stops a recording.
set -m
for flow in "$work"/qa/*.yaml; do
  name=$(basename "$flow" .yaml)
  mkdir -p "$work/run/$name"
  touch "$work/run/$name.start"
  sleep 1
  xcrun simctl io "$udid" recordVideo --codec h264 --force "$out/$name.mp4" >/dev/null 2>&1 &
  video=$!
  result=finished
  (cd "$work/run/$name" && maestro --device "$udid" test -e APP_ID=com.example.compassApp \
    --debug-output "$work/run/$name/debug" "$flow") > "$out/$name.log" 2>&1 || result="stopped early"
  xcrun simctl io "$udid" screenshot "$work/run/$name/zz-last-screen.png" >/dev/null 2>&1 || true
  stop_video $video
  # Name each screenshot after its flow. Maestro may save them here, in the debug folder or in its own.
  find "$work/run/$name" "$HOME/.maestro" -name '*.png' -newer "$work/run/$name.start" -not -name 'screenshot-*' 2>/dev/null |
    while read -r shot; do cp "$shot" "$out/$name--$(basename "$shot")"; done || true
  echo "$name: $result" | tee -a "$out/flows.txt"
  tail -25 "$out/$name.log"
done
