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

## PR 50: Problem 1, grab checks and takes a share in one step

- **A lock per envelope (`synchronized (env)`), not one for the service.** Taps on different
  envelopes never wait for each other. NOTES compares compare-and-set and splitting the
  shares in advance; this design was chosen because it's the easiest to read.
- **The risk call runs before the lock.** Holding a lock across a remote call would make
  every tap on that envelope wait for it. A global lock around it was 8 times slower in the
  simulation: 3.39 s instead of 0.44 s for 300 envelopes. The cost: taps to sold-out
  envelopes now pay for the risk call too. A pre-check before it would save that, but it
  would repeat all three checks, so it's left out for readability.
- **The ledger credit runs after the lock is released.** The share is already reserved, so
  the block stays short. `Ledger` itself isn't thread-safe until PR 51, which is why `drift`
  is still non-zero after this PR.
- **The test is high-contention, not slow:** 200 envelopes of 3 shares, 20 users
  double-tapping each, on 16 threads with no risk latency. A first version, with one
  envelope and a 1 ms risk check, caught the old code but missed checks placed between the
  risk call and the lock.
  - The old code failed it 10 of 10 times; checks outside the lock also failed 10 of 10.
  - It **doesn't catch** only the "already grabbed?" check moved outside the lock (0 of
    10): that gap is a few hundred nanoseconds and the threads rarely land in it. Code
    review covers it, not the test.
- **`refundExpired` doesn't take the lock yet.** That's Problem 5 (PR 55), so a refund can
  still race a grab after this PR.

## PR 51: Problem 2, the ledger is safe to credit from many threads

- **`ConcurrentHashMap.merge`, not a `synchronized` method or a `LongAdder`.** It's atomic per
  user, doesn't block credits to other users, and stays a one-line change. NOTES says why the
  other two lost.
- **`Long::sum` is a JDK method reference,** so no new lambda is written, and the PR stays at
  2 functions: `credit` and its test.
- **`total()` is unchanged.** On a `ConcurrentHashMap` it's weakly consistent while credits
  are still arriving. `Main` only reads it after every tap and refund has finished, so it's
  exact there.
- **The test makes 5,000 concurrent credits to one user** through `GrabServer`, with
  different envelopes so that PR 50's per-envelope lock doesn't serialize them.
  - At 2,000 credits, the old ledger failed only 9 runs in 10, and `HashMap.merge` 8 in 10.
  - At 5,000, both fail 20 runs in 20, the fix passes 20 in 20, and the whole suite still
    runs in about 1 second.

## PR 52: Problem 3, an integer-only splitter

- **Integer fen, not `BigDecimal` or a rounded `double`.** Every amount is already a `long`
  of fen, so integer math is exact and needs no rounding step. `BigDecimal` would also be
  exact, but adds a type and conversions for no gain here.
- **Kept the "double the mean" rule,** as the task asks: early and late grabbers have the
  same expected share. A plain uniform split of what's left would favour early grabbers.
- **Reserve 1 fen per person still to come.** That one cap is what guarantees every share,
  the last one included, is at least 1 fen. In ordinary envelopes it never binds, so the
  distribution only changes for tiny ones.
- **`Random.nextLong(bound)` needs Java 17,** which this problem already requires.
- **The test runs 400 seeds,** half of them tiny envelopes (a few fen more than the number
  of people) and half ordinary ones, and checks every share against all three rules.
- **The "above the mean" check was added because a wrong version slipped through.** A
  splitter capped at the mean instead of twice the mean passed every other check. Real
  shares land above the mean 1,196 times over these seeds; the check asks for more than
  1,000, and the capped version gives 0. The seeds are fixed, so the count doesn't vary.

## PR 53: Problem 4, a bounded pool that answers BUSY

- **Queue length is per worker (`threads × 500`), not a fixed number.** The bound is a
  waiting time: about 100 ms of backlog at about 0.2 ms a tap. More workers drain faster, so
  they can hold more. NOTES has the arithmetic.
- **`AbortPolicy`, with `submit` catching `RejectedExecutionException`.** A custom
  `RejectedExecutionHandler` can't return a value to the caller, so the catch is the simplest
  place to turn "full" into `BUSY`. NOTES says why not blocking, `CallerRunsPolicy` or
  `DiscardPolicy`.
- **A submit after `close()` also answers `BUSY`,** because a shut-down pool rejects the same
  way. That's what a client should see from a server that's stopping.
- **`Main` now retries `BUSY` taps after 1 ms**, like the app would. Without that, about
  20,000 of 35,000 taps were answered BUSY and dropped, the simulated day (which moves with
  handled taps) never reached expiry, nothing was refunded, and `unaccounted` read
  CNY 15,000 or so. With it, every line reconciles again, and it reports how many taps were
  retried. This makes `Main.run` the 4th function in this PR, which you approved.
- **The existing tests needed no change.** Their bursts (up to 8,000 taps on 16 threads) fit
  in the 16 × 500 queue, so none of them sees BUSY.
- **The test makes the queue fill deterministically.** One worker is stuck for 300 ms in the
  risk check, and the 600 taps behind it are on a missing envelope, which fails before the
  risk check, so the queue drains at once afterwards. It checks that exactly 100 taps get
  BUSY, that they're answered at once (all 600 submits in under 200 ms), and that the queue
  holds exactly 500.
- **Thread names and a graceful `close()` are left for PR 54,** as planned, to keep this one
  small.

## PR 54: Problem 4, named worker threads

- **Split from the graceful `close()`.** The plan had both in one PR, with 3 functions.
  Naming the threads also changes the constructor, which made 4, so `close()` and its test
  are the next PR instead. Each PR stays within 3 functions.
- **A lambda as the `ThreadFactory`,** with an `AtomicInteger` counter local to the
  constructor. It's the smallest factory that numbers its threads. A named class would be one
  more type for no gain.
- **Numbers count per server, not per JVM.** Two servers would both have a `hongbao-grab-1`.
  There's one server per process in production, and a counter per server keeps the names
  predictable in tests.
- **The threads stay non-daemon,** inherited from the creating thread. A daemon pool would
  let the JVM exit with accepted taps half done. Stopping cleanly is `close()`'s job.
- **The test finds the worker in a thread dump** (`Thread.getAllStackTraces()`), as you
  would during an incident. While a tap is held 200 ms in the risk check, exactly one thread
  has `RiskCheck` on its stack, and it must be `hongbao-grab-1`. It uses plain loops, not
  lambdas, to stay within 3 functions.
  - The default factory fails it (`pool-5-thread-1`), and so does a factory that leaves the
    number off (`hongbao-grab-`). The fix passed 10 runs in 10.

## PR 55: Problem 4, close() lets accepted taps finish, within a limit

- **The standard three steps,** as the `ExecutorService` javadoc shows them: `shutdown`, then
  `awaitTermination` with a limit, then `shutdownNow`. A reviewer recognises it at once.
- **The limit is a constant (1 s), not a constructor argument.** Changing the constructor
  would add a function to this PR, and nothing needs a different limit yet. 1 s is about ten
  times what a full queue takes to drain. The cost is that the test spends 1 s waiting it out.
- **Queued taps are cancelled after the limit, not just dropped.** `shutdownNow()` returns
  them without running them, and a future that never completes hangs its caller. Cancelling
  makes `get()` throw `CancellationException` instead.
- **Interrupted taps still finish in this simulation.** `RiskCheck` parks, and a park returns
  early on interrupt, so a tap interrupted in its risk check goes on to pay. A real remote
  call would throw on interrupt and the tap would fail. I left `RiskCheck` alone, because
  changing it is outside this PR and the test only needs the risk call to stop waiting.
- **`Main` needs no change:** it reads every future before `close()`, so the wait is
  instant there.
- **The test has two halves.**
  - 5 accepted taps on 1 worker must all be finished when `close()` returns, and a tap after
    it must get `BUSY`.
  - A tap stuck for 10 s must make `close()` return after 1 to 1.5 s, with the tap queued
    behind it cancelled.
  - It caught each of 4 wrong versions: `shutdown` only (the old code), `shutdownNow` at
    once, waiting with no limit, and `shutdownNow` without cancelling the queue. The fix
    passed 10 runs in 10.

## PR 56: Problem 5, a refund takes the envelope's lock

- **The same per-envelope lock as `grab`,** not a new lock or an atomic flag. Every change to
  an envelope's money now happens under one lock, so there's one rule to review. An
  `AtomicBoolean` for `refunded` would stop two refunds, but not a grab that read the
  remainder a moment earlier.
- **The lock is held per envelope, and the sweep walks the map without one.** The sweep
  never blocks every grab at once, only the one envelope it's refunding, for a few
  instructions.
- **The ledger credit runs after the lock is released,** as in `grab`.
- **The test staggers expiry.** Envelope e expires once about 8e + 4 taps are handled, and
  the test thread sweeps while the pool grabs, so each refund lands while its envelope's
  grabs are in flight. For every envelope, what grabbers got plus what the sender got back
  must equal its total.
  - The old code fails 10 runs in 10 (about 17 of 1,000 envelopes wrong per run). Reading
    the amount before taking the lock fails 10 in 10, and so does locking the service
    instead of the envelope. The fix passes 10 in 10.
  - The test has one sweeping thread, so it doesn't test two sweepers at once. Re-checking
    `refunded` inside the lock covers that case, by the same argument as `grab`.
- **`./build.sh run` didn't show this race after PR 53.** With the old refund code it read
  CNY 0.00 unaccounted in 45 of 45 runs (seeds 1 to 15, `--expiry` 20, 50 and 80). Every
  envelope there expires at the same moment, so the window is one instant per run. The test
  is the evidence for this fix, not the simulation.

## PR 57: answers to the follow-up questions

- **Notes only, no code.** The follow-ups are discussion questions, so this PR has no test of
  its own. `tests/test_codebase_notes.py` still checks NOTES, so every file and function it
  names in backticks exists.
- **Each answer gives a default and its trade-off,** not a survey. In an interview, a
  committed answer with its reasons reads better than a list of options.
- **Linked back to this round's code** where it helps: the unbounded queue is Problem 4, the
  per-envelope lock becomes the store's atomic operation, and the reconciliation job is
  `Main`'s `unaccounted` check.
- **Sub-headings (`###`), not numbered `##` sections.** The notes test reads `## 1.` to `## 4.`
  as the Problem 0 answers and requires them to be consecutive.

## PR 69: merge `main` for the CI fix

- **Why:** CI on this branch runs problem 02's Go tests too, and problem 02's planted map race
  crashed them about 1 run in 400 (`fatal error: concurrent map writes`). PR 62 fixed that on
  `main` by running the Go tests on one CPU. Its reasoning is in problem 02's `Decisions.md`.
- **A merge, not a cherry-pick:** `main` had nothing else this branch lacks, so merging keeps
  the two in step and adds only PR 62's 21 lines.
- **No new test and 0 functions:** the change is to CI config, and the existing suites are the
  test.
