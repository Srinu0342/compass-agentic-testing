# How we test

**Developers own automated tests.** They write them with the change, at the cheapest level that proves the behaviour:

| Level | Use it for | Where |
|---|---|---|
| Unit or widget | Logic, validation, one screen | `app/test/` |
| Integration | A journey across screens | `app/integration_test/` |
| Maestro | One or two key journeys with screenshots, run on Bitrise | `app/.maestro/` |

**QA checks independently.** QA doesn't write or change tests or app code. QA:

1. Checks whether each acceptance criterion is really covered by a test.
2. Tests what isn't covered, by using the app and trying to break it.
3. Lists what only a person can judge.
4. Reports with evidence, and tells the developer which tests are missing.

**A criterion is covered only if** a test would fail when the behaviour breaks. A test with a similar name, or one that passes through the screen without checking the result, doesn't count.

**A person decides** about brand, tone, whether something makes sense to a new user, accessibility on a real device, and whether to release.
