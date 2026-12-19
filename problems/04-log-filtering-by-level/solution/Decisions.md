# Decisions for problem 04

How each PR's decisions were made, and what they trade away.

## PR 58: Problem 0 notes

- **The fixes go on a `solution-04` branch made from `main`,** as with problems 02 and 05. `main`
  keeps the question with its planted bugs, so it can still be practised.
- **Notes in `solution/NOTES.md`, not `NOTES.md` at the problem's root.** TASKS.md asks for
  `NOTES.md`; putting it under `solution/` matches problems 02 and 05, and keeps answers apart
  from the question.
- **Numbered sections `## 1.` to `## 4.`** match Problem 0's four questions. That's the format
  `tests/test_codebase_notes.py` expects, and it now checks this file too: the test finds
  every problem with `build.sh` and a `solution/NOTES.md`. So every class and method named in
  backticks here must exist in `src/`.
- **Section 1 names each method, not just each class,** because that's what lets the test
  catch a note that a later fix leaves pointing at code that's gone.
- **No code changes,** as Problem 0 says.
- **The notes test is brought over from `solution-05`.** On `main`, `tests/test_codebase_notes.py`
  only reads Go, so it would have ignored these notes. PR 49 taught it Java, but only on
  `solution-05`. This PR copies that version unchanged (23 lines), rather than rewriting it,
  so the two branches don't drift apart. It still passes for problem 02's notes.
  - It caught each of 5 wrong notes I tried: a method on the wrong class
    (`Logger.recordFiltered()`), two methods that don't exist (`AsyncDispatcher.dispatch()`,
    `EventGenerator.generate()`), a renamed `CountingAppender` method, and a section numbered
    5 instead of 4.

## PR 59: Problem 1, levels compare by severity

- **Fix the order and the comparison, not just one.** Reordering the enum fixes every place
  that sorts or compares by declaration order, including ones nobody has found yet. Using
  `isAtLeast` in `isEnabled` means the threshold no longer depends on that order. Moving
  NOTICE changes `Level.ordinal()`, but nothing here persists ordinals, so that's safe.
- **Not a `severity`-based `Comparator` passed to the `TreeMap`.** That would fix one map and
  leave the trap in place for the next one. With the declaration in order, every sorted view
  is right by default.
- **The test checks every threshold against every level** (7 × 7 pairs) through a real logger,
  then checks that the `by level` map comes out in severity order. Checking only WARN and
  NOTICE, the two the task mentions, would miss a future level declared out of place.
  - It catches the old code, the half-fix that changes `isEnabled` without reordering, and an
    `isAtLeast` changed to `>`.
  - Reordering alone, keeping `compareTo`, passes: it's correct behaviour, just less
    explicit.
- **2 functions:** `isEnabled` and the test. The enum reorder isn't a function.
