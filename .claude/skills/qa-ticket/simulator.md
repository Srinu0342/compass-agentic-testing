# QA on the local iPhone simulator

Find its id with `xcrun simctl list devices booted`. In the Claude desktop app, drive it with the iOS Simulator `control` tool: `attach` first, then pass the same device on every call. Use only one simulator.

Build and install the current code first:

    cd app && flutter build ios --simulator --debug --target lib/main_development.dart

The app is `app/build/ios/iphonesimulator/Runner.app`, id `com.example.compassApp`. Restart it between checks, so one doesn't affect the next.

**Quickest booking:** Book New Trip → Europe → Add Dates, pick two days, Save → + guest → Search → Amalfi Coast → tick one activity → Confirm → Home.

- **Double taps:** taps have a gap between them. If a truly instant double tap matters, use Bitrise, or say it wasn't tested and list it under `tests_needed`.
- **Rotation:** take a new screenshot before tapping again. `simctl` screenshots leave out the camera cut-out, so for problems near the screen edge use the tool's own image.
- **Text size and dark mode:** check `extra-extra-extra-large` (largest standard) and `accessibility-extra-extra-extra-large` (largest of all), and say which one shows a problem. Note the settings first and put them back afterwards.

      xcrun simctl ui <id> content_size <size>
      xcrun simctl ui <id> appearance dark

- **Save a screenshot:** `xcrun simctl io <id> screenshot reports/<ticket>/screens/ac<number>-<what-it-shows>.png`
