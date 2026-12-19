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

## PR 60: Problem 1, a threshold per appender

- **Thresholds live in `LogManager`, keyed by appender name, not inside each appender.** Every
  appender gets one without changing the `Appender` interface or its 3 implementations, and
  appender names are already unique in a process. A wrapper appender (a decorator with its own
  threshold) was the other option. It would also work for any appender, but needs a class with
  4 methods (`name`, `append`, `flush`, `close`) for the same effect.
- **Checked in `dispatch`, on the producer thread.** Filtering before the queue keeps work off
  the single dispatcher thread. The map is a `ConcurrentHashMap`, so changing a threshold
  mid-run is safe: each event sees either the old or the new value.
- **An event no appender wants is still queued and counted as delivered.** Skipping it would
  make the pipeline's `created` and `delivered` counts disagree for a reason that isn't a
  loss. It costs a queue slot, which only matters if every appender has a high threshold.
- **The test** uses two appenders on `root`, `console` at WARN and `counter` with none. The
  counter must see all 4 events, the console only WARN and ERROR, and after the threshold is
  removed the console must see INFO again.
  - It caught 4 wrong versions: thresholds ignored, a strict `>` comparison, an event dropped
    for everyone when one appender doesn't want it, and `null` stored instead of removed.
- **3 functions** (`setAppenderLevel`, `dispatch` and the test), as you allowed for this PR.
- **`--console-level` in `Main` is the next PR,** to keep this one small.

## PR 61: Problem 1, `--console-level`

- **`--console-level` implies `--console`.** Asking for a console threshold without a console
  would do nothing, so it's simpler to treat the flag as "show the console, from this level".
- **Parsed with `Level.parse`,** like `--levels`, so it's case-insensitive and accepts
  `WARNING`. `Level.valueOf` would reject `warn`.
- **No threshold is set when the flag is absent.** `setAppenderLevel("console", null)` removes
  it, so the console prints everything that passes the loggers, as before.
- **The test runs `Main.main` itself** and captures stdout: `--events 2000 --sources waf
  --console-level warning`. Every console line must be WARN or above, there must be at least
  one, and the summary's `by level` must still include INFO, proving the counter wasn't
  limited too. Running `Main` end to end is the only way to test flag parsing without
  splitting `main` into more functions.
  - It caught the old `Main` (which rejects the flag and exits with code 2), a parsed flag
    that's never applied, a threshold set on the counter instead of the console, and
    `valueOf` instead of `parse`. The fix passed 10 runs in 10.
- **2 functions:** `Main.main` and the test.

### CI fix in PR 61: Go tests run on one CPU

- **Why:** this PR's first CI run failed in problem 02, not problem 04: `fatal error: concurrent
  map writes` in `Validator.Validate`. That's the data race planted in problem 02 on `main`
  (fixed only on `solution-02`). It crashes at random: 13 of 100 test processes locally, each
  running the suite 50 times, so about 1 suite run in 400. The same commit passed on its push run.
- **Fix:** the workflow's Go step sets `GOMAXPROCS=1`. Two goroutines then never run at the same
  instant, so the runtime's map check can't fire: 0 of the same 100 processes crashed.
- **Rejected:** fixing the race on `main` would give away problem 02's answer. Changing problem
  02's tests would change the question. A re-run only hides the flake.
- **Trade-off:** CI no longer runs Go goroutines in parallel. The CI promise is only that the
  codebases build and pass their own suites, and `solution-02`'s fixed tests pass on one CPU
  (5 runs in 5). Races are found with `go test -race`, which this doesn't affect.
- **0 functions** (a 5-line workflow change).
## PR 63: Problem 2, filters change at runtime

- **An immutable snapshot behind one `volatile` field, not a lock or two concurrent sets.**
  Reads happen on every event, from 4 threads; writes happen when a person types a command.
  So reads should be as cheap as possible, and a write can afford to build a new object. Two
  separately updated fields (a concurrent set of muted sources and a `volatile` tag) would let
  an event see the new mute with the old tag. A read-write lock would be correct, but makes
  every event pay for it.
- **One call replaces the whole filter,** rather than separate mute and unmute methods. It
  keeps the API to one method and makes "what's in force now" a single value. The cost is that
  the caller must pass the full filter each time.
- **Checked in `dispatch`,** after the event is built, rather than in `Logger.log`. Checking in
  `Logger.log` would skip building filtered events, but needs a 4th function. Filtered events
  are rare enough at incident time that building them is cheap.
- **The test runs 4 real `EventGenerator` threads** (100,000 events each, at TRACE so every
  source runs at the same speed). While they run, it mutes `dns`, then switches to
  `security` only, recording the sequence number at each change. Every delivered event must
  fit the filter in force when it was numbered, and every source must still reconcile:
  produced = filtered + delivered.
  - The changes happen early (after 10,000 and 20,000 of 400,000 events), and the test fails
    if the producers have already finished. With the changes at 30,000 and 60,000, 1 run in
    the first 10 failed without saying why. After moving them earlier: 0 failures in 50
    runs, 20 of them with 4 suites at once.
  - It caught ignored filters, filtered events not counted, and the tag check inverted.
  - It **doesn't catch** reading the `volatile` field twice instead of once: that race needs
    a change to land between two reads a few nanoseconds apart. Code review covers it.
- **3 functions** (`setFilters`, `dispatch` and the test), as you allowed for this PR.

## PR 64: Problem 3, shutdown delivers the queue

- **No interrupt.** The worker waits in `poll` with a 50 ms timeout, so it notices
  `running = false` quickly without one. An interrupt could also land inside an appender and
  break the event it was writing (an interrupted `FileChannel` closes, for example).
- **The backlog is delivered on the closing thread, after the worker has exited.** The other
  choice was to let the worker drain the queue before exiting (`while (running || !queue.isEmpty())`).
  That's arguably cleaner, but it changes `loop` as well as `shutdown`, which would be 3
  functions with the test. Delivering on the closing thread keeps appenders single-threaded
  as long as it only starts once the worker is gone, which `worker.isAlive()` checks.
- **One limit of 2 seconds for the whole shutdown,** not one per step, so `close()` has a
  known upper bound (except for an appender that hangs on the closing thread; see NOTES).
  The test's 50,000-event backlog is delivered well within it (nothing is dropped).
- **Leftovers are counted in `dropped_queue_full`,** not a new counter. A new stat would mean
  changing `LogManager.stats` too. The name is now slightly wrong (it also counts events dropped
  at shutdown); this is noted in the javadoc.
- **Known gap:** a producer that passes `submit`'s `running` check just before shutdown starts
  can still enqueue after the drain. `Main` waits for every producer before `close()`, so it
  can't happen there. Closing that gap needs a lock or a counter shared with `submit`.
- **The test** fills a 50,000-slot queue through a console appender writing to memory, so the
  worker falls behind, then calls `close()`. Everything must be delivered and nothing dropped.
  It also checks that a backlog existed at close, so it can't pass by accident.
  - The old code failed 10 runs in 10, delivering 294–1,571 of 50,000.
  - It caught a join with no drain (2,089 delivered) and a drain that counts instead of
    delivering (48,838 dropped).
  - It doesn't catch: still interrupting the worker (the drain then delivers everything
    anyway), delivering while the worker is still alive, or no time limit. Each of those needs
    an appender that blocks, which is another class with methods, over this PR's function
    budget.
- **Simulation:** `./build.sh run --events 20000` showed `unaccounted total: 0` in 8 runs in 8,
  and 3 in 3 with `--console`.
- **2 functions:** `AsyncDispatcher.shutdown` and the test.

## PR 65: Problem 4, audit events pass every filter

- **One rule, checked where each filter is.** `Logger.log` skips the level check and
  `LogManager.dispatch` skips the runtime filters and appender thresholds when an event has the
  `security` tag. The tag name is one constant, `LogManager.AUDIT_TAG`, so the three places
  can't disagree.
- **Every appender, the console included.** The task says thresholds must never drop an
  audit event, so there's no per-appender opt-out. NOTES lists what that costs.
- **Two existing tests changed, because the policy changed what they should check.**
  - `--console-level` test: console lines must be WARN or above, *or NOTICE*. All of waf's NOTICE
    events are tagged `security`, and the default console pattern doesn't print tags, so the
    level is how the test tells them apart.
  - Runtime filters test: once `dns` is muted, its delivered events must be tagged `security`.
    Before, muted `dns` let nothing through.
- **The new test** sets all four filters at once: logger level FATAL, appender threshold FATAL,
  `dns` muted, only `page`. Then it logs 6 events: a TRACE security event from the muted
  source, which nothing may drop; a FATAL `page` event from waf, which passes everything; and 4
  events with no `security` tag, each dropped by exactly one filter. The first two must arrive
  and the other 4 must be counted as filtered.
  - It fails the code before this PR, and catches each bypass left out (level, filters,
    thresholds), and "any tag bypasses" in either `Logger.log` or `dispatch`.
- **5 functions** (you allowed this): `Logger.log`, `LogManager.dispatch`, the new test, and
  the 2 updated tests.

## PR 66: Problem 4, audit counts per source

- **Counted at the two ends,** in the generator and in the counting appender, not in
  `LogManager`. A count inside the pipeline would only prove the pipeline agrees with itself.
- **`ConcurrentHashMap<String, Long>` with `merge(source, 1L, Long::sum)`,** not `LongAdder`
  like the existing counters. `merge` is atomic per key and needs no lambda, which keeps this
  PR at 3 functions. Contention isn't a concern: in the generator each source has its own
  thread and key, and the appender is called by one thread.
- **Exposed as read-only views** (`Collections.unmodifiableMap`) in public fields, rather
  than snapshot methods, also for the function budget. Callers copy them when they need a
  snapshot (`new TreeMap<>(...)`). `PRODUCED` is already a public field, so this matches.
- **The test** runs the 4 generators on the test thread (5,000 events each, so no load and no
  drops) and checks, per source: some but not all events are audit events; produced equals
  delivered; and delivered equals a count of `security` events in a `MemoryAppender`.
  - It catches the appender counting every event, the generator counting every event, the
    appender counting the wrong tag, and counts keyed by logger name instead of source.
  - It doesn't catch the generator counting *any* tagged event: every tag set it emits
    includes `security` (`page` always comes with it), so for this data the two are the same.
- **Under load** (a full queue) is the next PR's test, once audit events wait for room.
- **3 functions** (you allowed this): `EventGenerator.emit`, `CountingAppender.append` and the test.

## PR 67: Problem 4, a full queue drops no audit event

- **The producer waits, in `submit`.** The alternatives:
  - a separate audit queue: two queues and one worker would make per-source order depend on
    how the worker interleaves them;
  - evicting a non-audit event to make room: `ArrayBlockingQueue` can't remove from the middle
    cheaply, and it still fails when the queue is all audit events;
  - an unbounded queue for audit events: trades a blocked producer for running out of memory.
  Waiting keeps one queue, one order and a fixed memory bound.
- **50 ms steps, re-checking `running`,** rather than `put`, which waits forever. `put` would
  strand a producer when shutdown stops the worker; this way it gives up and counts the drop.
- **The worker never waits** (`Thread.currentThread() != worker`). It is the only thread that
  makes room, so waiting would deadlock.
- **The test** runs the 4 generators on their own threads, logging everything (`root=TRACE`)
  into an 8-slot queue. Per source, audit events produced must equal audit events delivered, in
  increasing `seq` order. It also checks the queue really overflowed (`dropped_queue_full > 0`),
  so it can't pass without load.
  - The code before this PR fails it 3 runs in 3 (auth: 20–1,164 of 2,012 audit events).
  - It catches every event waiting (no drops at all), waiting for the wrong tag, and delivering
    the audit event on the producer thread when the queue is full (out of order).
  - It doesn't catch: waiting only once for 50 ms, since the worker always makes room within
    that time here; no worker check; or `put` instead of steps. Each needs an appender that
    stalls or logs, which is another class with methods, over the function budget.
  - It passed 20 runs in 20 with 4 suites running at once. The suite takes about 3 seconds.
- **2 functions:** `AsyncDispatcher.submit` and the test.

## PR 68: Problem 4, audit counts in the summary

- **Two columns, `audit` and `audit lost`,** rather than audit produced and audit delivered. The
  number that matters is the loss, and it should always be 0, so it's printed directly. Its
  total gets its own line, next to `unaccounted total`.
- **Lost = produced − delivered, per source,** from the two counters of PR 66. It doesn't
  subtract filtered events: audit events can't be filtered any more, so any gap is a loss.
- **The test calls `Main.printSummary` directly** after running the 4 generators on the test
  thread, then checks each source's printed `audit` and `audit lost`, and the total, against the
  counters.
  - The counters are global to the JVM, and earlier tests have added to them, so the printed
    loss in this test isn't 0 (only this test's own events reach its counter). The test
    compares the printed numbers with the counters instead of expecting 0. The real check that
    nothing is lost is PR 67's test, and a real run prints `audit lost total: 0`.
  - It catches the `audit` column showing delivered events, the loss computed from all
    delivered events, the total never added up, swapped columns, and every row showing auth.
    Some of these are caught only because earlier tests made the counters differ: if this test
    ran alone, produced would equal delivered, and "the `audit` column shows delivered" would pass.
- **2 functions:** `Main.printSummary` and the test.
