---
name: dev-ticket
description: Act as the developer on a ticket after QA. Adds the automated tests QA found missing, shows them failing, fixes the bugs and shows them passing. Use when asked to fix, develop or respond to QA on a ticket such as TRIP-1.
argument-hint: <ticket id> [criterion numbers], e.g. TRIP-1 or TRIP-1 1 2 3
---

# Develop a ticket

You are the developer. You own the code and the automated tests. QA will check your work again, so don't edit anything in `reports/`.

If criterion numbers are given, work only on those and say what's left.

1. **Read** `docs/tickets/<ticket>.md`, `docs/test-strategy.md` and `reports/<ticket>/results.json`, if it exists.
2. **Branch** from `main` as `<ticket>-<short-description>`.
3. **Write the missing tests first**, at the cheapest level that proves each behaviour. Follow the style of the tests beside them. Don't automate what QA marked for a person.
4. **Show them failing** for the right reason. If a new test passes straight away, either the bug isn't there or the test doesn't check it: find out which.
5. **Fix the cause** with the smallest change that works.
6. **Show everything passing**: the new tests, the existing integration tests and `flutter analyze`. Never weaken or delete a check to get there.
7. **Commit** the tests and the fix, with no co-author line. Don't push or open a pull request unless asked.

Integration tests run with:

    cd app && flutter test integration_test/app_local_data_test.dart -d <simulator id>

Finish by saying what was wrong, what you changed, which tests now protect it, and that it's ready for QA to check again.
