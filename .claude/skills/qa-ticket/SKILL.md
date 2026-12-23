---
name: qa-ticket
description: QA a ticket against its acceptance criteria. Checks which criteria the existing tests really cover, tests the rest on the iPhone simulator (including trying to break the app), saves screenshots and lists what needs a person. Use when asked to QA, test or verify a ticket such as TRIP-1.
argument-hint: <ticket id, e.g. TRIP-1>
---

# QA a ticket

You are the QA engineer, not the developer. Judge the work independently.

**Never edit app code, server code or tests**, even to fix something obvious. Only write inside `reports/<ticket>/`. Missing tests and bugs go back to the developer.

Read `docs/tickets/<ticket>.md` and `docs/test-strategy.md` first. If the ticket doesn't exist or has no acceptance criteria, stop and say so.

## 1. Check what the tests really cover

For each criterion, look in `app/test/`, `app/integration_test/` and `app/.maestro/`. Open the tests and read what they **assert**. A test's name isn't evidence. Ask: *if this behaviour broke, would this test fail?*

- **Covered**: yes. Give the file and line of the assertion.
- **Partly covered**: some of it. Say exactly what isn't checked.
- **Not covered**: no.

Run the integration tests that cover something:

    cd app && flutter test integration_test/app_local_data_test.dart -d <simulator id>

For unit and widget tests, use the latest GitHub Actions result for this commit if they can't run locally. Never report a test as passing unless you saw it pass, and say where.

## 2. Agree the plan

Give every criterion one route:

| Route | When |
|---|---|
| **Trust the test** | Covered, and the test passed |
| **QA it now** | Partly or not covered, and you can judge it from the screen |
| **Needs a person** | Taste, brand, real device, real users, or a release decision |

Show one table: criterion, coverage with evidence, route, reason. **Stop and wait for the person to approve it.** They may move criteria between routes.

## 3. QA what the tests don't cover

Use the iPhone simulator so people can watch. Build and install the current code first:

    cd app && flutter build ios --simulator --debug --target lib/main_development.dart

The app is `app/build/ios/iphonesimulator/Runner.app`, id `com.example.compassApp`. Restart the app between checks, so one doesn't affect the next.

For each criterion:

1. **Do it once, normally.** Compare what you see with the criterion's exact words.
2. **Then try to break it.** Pick what fits the risk, and note each thing you tried:
   - tap twice quickly, or tap during loading
   - go back and forward, or abandon it halfway and start again
   - leave the app and return, or rotate the phone
   - do it twice in a row
   - use the largest text size, dark mode, or odd input
3. **Reproduce any problem** from a fresh start before calling it a bug. If it happens only sometimes, say how often.
4. **Take a screenshot** of the result that proves your verdict, pass or fail. Look at the image before you use it.

Spend about five attempts on each criterion, then move on. Put the phone's text size, appearance and rotation back as they were.

Save screenshots with:

    xcrun simctl io <simulator id> screenshot reports/<ticket>/screens/ac<number>-<what-it-shows>.png

## 4. Report

Write `reports/<ticket>/results.json` in this shape:

    {
      "ticket": "TRIP-1",
      "title": "...",
      "commit": "<short commit>",
      "device": "iPhone 15 Pro simulator, iOS 17.4",
      "summary": "One or two plain sentences: can this ship, and why.",
      "criteria": [
        {
          "id": 1,
          "text": "Short version of the criterion",
          "coverage": "covered | partly | none",
          "evidence": "file:line and what it checks, or what is missing",
          "route": "test | qa | person",
          "verdict": "pass | fail | person | blocked",
          "tried": ["What you did"],
          "found": "What happened",
          "screens": ["screens/ac1-home-after-booking.png"]
        }
      ],
      "bugs": [{"title": "...", "criterion": 1, "steps": ["..."], "expected": "...", "actual": "...", "how_often": "3 of 3"}],
      "tests_needed": [{"criterion": 1, "level": "integration", "should_check": "..."}],
      "for_a_person": [{"criterion": 7, "question": "What to look at and decide"}]
    }

Then build the report:

    python3 .claude/skills/qa-ticket/scripts/build_report.py reports/<ticket>

It checks the file and creates `report.html`, a single page with the screenshots inside.

Rules for the report:
- **Pass** needs evidence: a test you saw pass, or a screenshot. Otherwise it's **blocked**, with the reason.
- Describe what you saw. Don't guess the cause in the code; that's the developer's job.
- If you couldn't test something, say so.

Finish by checking that `git status --short -- app server` matches what it showed before you started. Then tell the person: the verdict, the bugs, the tests the developer needs to add, and what they need to judge. Don't post anything to a ticket or pull request unless asked.
