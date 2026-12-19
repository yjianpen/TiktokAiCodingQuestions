# Problem 05 decisions

## PR 48: the simulated round

- **A codebase with planted bugs, like problems 02 and 04,** not a written answer. The report
  gives only the topic (Java thread pools and concurrency, with red envelopes), and that topic
  is learned by finding races in running code. The cost: the round is ours, not the reported
  one, and both READMEs and TASKS.md say so.
- **Java 17, no dependencies, and problem 04's `build.sh` and `TestRunner`,** because the
  topic names Java thread pools and CI already runs `problems/*/build.sh test`. That means no
  CI change.
- **The tests pass at the start, and the bugs show in `./build.sh run`.** CI expects practice
  codebases to pass their own tests, and the tests only cover single-threaded behaviour, as
  in problem 04. `Main`'s reconciliation has one line per bug, each of which should read 0.
- **Five bugs, one per problem, each with its own symptom line:**
  - check-then-act in `grab`: `oversold` and `double grabs`;
  - a `HashMap` ledger: `drift`;
  - a floating-point splitter: `bad shares`;
  - an unbounded `Executors` pool: `peak queue depth`;
  - a refund racing a grab: `unaccounted`.

  Each can be fixed and tested on its own, in the 45 minutes problem 04 uses.
- **`RiskCheck` sleeps 0.2 ms between the check and the update.** That widens the race window
  the way a real anti-fraud call would, so the races show on every run without artificial
  sleeps. It also sets up the tradeoff in problem 1: holding a lock across a remote call.
- **The ledger loses updates quietly (`get`, then `put`).** `HashMap.merge` was tried first,
  but it detects the concurrent change and throws `ConcurrentModificationException`, which
  aborted the simulation instead of showing the drift.
- **Time is simulated,** one day in step with the grabs handled, with expiry at 80% of it.
  A wall-clock expiry was tried first, but this container finished the rush in 120–300 ms,
  so it expired either everything or nothing; other machines would differ again. A clock
  driven by `Main` lagged the worker threads, so the service counts grabs instead.
- **Money is `long` fen, printed as `CNY 1,234.56`.** `¥` printed as `?` under a POSIX
  locale, so the sources stay ASCII-only. The float in `Splitter` is the planted bug:
  problem 3 asks for integer arithmetic.
- **Checked on five seeds:** every symptom shows on each. With `--threads 1`, only the
  splitter's bad shares remain, which shows the rest come from concurrency.
- **Exempt from the PR size limits, once,** at the user's request: this is the question, not
  the answer. The fixes will go on a `solution-05` branch, within the limits.

## PR 49: Problem 0 notes, and the notes test reads Java

- **The notes describe the code as it is on `main`, bugs included,** since that's what
  Problem 0 asks about. Later fix PRs add their own sections to `NOTES.md` instead of
  rewriting these.
- **Shared state is a table: written by, read by, protected or not.** That's the map
  Problems 1, 2 and 5 work from, and it shows `refunded` is neither locked nor
  `volatile`.
- **The existing notes test gains Java instead of getting a new test,** so one function
  changes and problem 02 keeps the same checks. Java methods are found with a regex for
  4-space-indented class members ending in `{`. That's enough for one-class-per-file code
  like `hongbao`, but it isn't a Java parser. The cost: a nested type's methods are filed
  under the outer class.
- **Section numbers must run 1, 2, 3, ... instead of exactly 1–5,** because problem 05's
  orientation has 4 questions and problem 02's has 5. Fix PRs can add sections headed
  `## Problem N:` without breaking the check.
- **JDK classes are named without `()`** (`ThreadPoolExecutor`, `FutureTask`), so the
  test doesn't look for them in `src/`.
