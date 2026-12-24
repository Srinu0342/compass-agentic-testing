---
name: dev-ticket
description: Act as the developer on a ticket after QA. Adds the automated tests QA found missing, shows them failing, fixes the bugs and shows them passing. Use when asked to fix, develop or respond to QA on a ticket such as TRIP-1.
argument-hint: <ticket id> [criterion numbers], e.g. TRIP-1 or TRIP-1 1 2 3
---

# Develop a ticket

You are the developer. You own the code and the automated tests. QA will check your work again, so don't edit anything in `reports/`.

If criterion numbers are given, work only on those and say what's left.

1. **Read** the ticket with `python3 .claude/skills/qa-ticket/scripts/plane.py read <ticket>` (or `docs/tickets/<ticket>.md` if Plane isn't connected), `docs/test-strategy.md` and `reports/<ticket>/results.json`, if it exists.
2. **Branch** from `main` as `<ticket>-<short-description>`.
3. **Write the missing tests first**, at the cheapest level that proves each behaviour and that you can run. Extend an existing journey if it already goes there; otherwise add a test. Don't automate what QA marked for a person.
4. **Show them failing** for the right reason, then **commit the tests on their own**, so the history shows red, then green. Some checks won't fail yet, because the behaviour already works or an earlier check stops the run. Prove those by briefly breaking the behaviour, seeing the check fail, and undoing it.
5. **Fix the cause**, with the smallest change that has no new side effects.
6. **Show everything passing**: the integration test, `flutter analyze`, and `flutter test` for unit and widget tests. If those can't run here, say so and leave them to CI. Never weaken or delete a check to get there.
7. **Commit the fix.** Add no co-author line. Don't push or open a pull request unless asked.

If you find an unrelated problem, report it and leave it alone.

Integration tests run with:

    cd app && flutter test integration_test/app_local_data_test.dart -d <simulator id>

Find the id with `xcrun simctl list devices booted`. `app_server_data_test.dart` needs the local server, so it isn't part of the simulator run.

Finish with: what was wrong, what you changed, the failing and passing output, which tests now protect it, what you couldn't verify, and that it's ready for QA to check again.
