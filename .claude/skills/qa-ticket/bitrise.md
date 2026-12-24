# QA on Bitrise

You write short Maestro flows, Bitrise runs them on an iPhone simulator, and you judge the screenshots and videos. Nothing you send is stored in the repo.

**Each build costs credits and takes about five minutes.** Use at most two per ticket unless the person allows more: the first covers every criterion, the second reproduces problems and follows up on surprises. Make sure you test the right code: use `--branch`, and check the commit in `build.json`.

## Write the flows

Put them in `reports/<ticket>/flows/`, one per scenario, named `ac<number>-<what-it-tries>.yaml` in small letters. Keep each one short, so an early stop doesn't hide the rest.

    appId: ${APP_ID}
    ---
    - runFlow: ../book_trip.yaml
    - tapOn: ".*Alaska, North America.*"
    - waitForAnimationToEnd
    - takeScreenshot: alaska-trip

- `../book_trip.yaml` starts the app fresh, books Amalfi Coast for tomorrow and the day after, and ends on the home screen. To start without a booking, use `- launchApp: {clearState: true}` and wait for "Book New Trip".
- A fresh app has one trip: "Alaska, North America".
- Text matches the whole label, so wrap it in `.*`. Known ids: `add-guests`, `home-button`, and `<activity>-checkbox` for activities. Look in `app/.maestro/book_trip.yaml` for steps that work.
- **Take a screenshot before and after every step that matters.** You judge from pictures, so don't rely on a flow passing.
- Mark your own checks `optional: true`, so the flow carries on and you see the rest.
- **Swipe across the whole row, by position.** Swiping from an element starts at the middle of its text, which is too short to count. The first trip on the home screen is about 33% down an iPhone 16 Pro; each further trip is about 11% lower. Check the "after" screenshot to see that the swipe did something.

Ways to be an impatient user:

| Try | Step |
|---|---|
| Swipe a row away | `- swipe: {start: "90%, 33%", end: "10%, 33%", duration: 300}` |
| Tap very fast | `- tapOn: {text: "Confirm", repeat: 2, delay: 40}` |
| Leave and come back | `- pressKey: Home`, then `- launchApp: {stopApp: false}` |
| Turn the phone | `- setOrientation: LANDSCAPE_LEFT`, then `PORTRAIT` |
| Wait for something to go | `- extendedWaitUntil: {notVisible: "Some text", timeout: 15000}` |

## Run them

    python3 .claude/skills/qa-ticket/scripts/bitrise.py explore reports/<ticket>/flows reports/<ticket>/run-1 --branch main

It checks the flows, starts the build, waits, and downloads the results. Run it in the background and give the person the build link straight away, so they can watch. If waiting is interrupted, use `bitrise.py fetch <build id> <folder>` instead of starting again.

## Judge the results

In the results folder:

- `flows.txt`: which flows finished and which stopped early
- `<flow>--<screenshot>.png`, and `<flow>--zz-last-screen.png` for where it ended
- `<flow>.mp4`: a video of the whole flow
- `<flow>.log`: what Maestro did
- `device.txt` and `build.json`: the phone, commit, link and credits

**Look at every screenshot.** A flow that stopped early isn't a bug by itself: it may be a mistake in your flow. A flow that finished isn't a pass either. Compare what you see with the criterion's words.

Copy the screenshots that prove your verdicts to `reports/<ticket>/screens/ac<number>-<what-it-shows>.png`. In `results.json`, set `device` to the phone in `device.txt` plus "on Bitrise", and put the build link in `summary`.

**Not covered here:** text size and dark mode need the local simulator. VoiceOver needs a person with a real iPhone.
