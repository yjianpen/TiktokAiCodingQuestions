# Practice round: `seclog`, a security event logging pipeline

**Time limit: 45 minutes, four problems in sequence.** This copies the reported format. Don't open the next problem until the current one is done, and expect not to finish all four. Use your own AI coding tool and share your screen.

**Language:** Java 17+, no build tool and no dependencies.

```bash
./build.sh test                       # 6 tests, all passing at the start
./build.sh run --events 20000         # four services log concurrently, then a reconciliation summary
./build.sh run --console --events 50  # also print every delivered event
```

## The system

Four security services each log from their own thread through one shared pipeline:
- `auth`: logins
- `waf`: the web application firewall
- `edr`: endpoint detection
- `dns`: DNS queries

`Logger` decides whether an event passes the level threshold. `AsyncDispatcher` queues the event, and a single worker thread hands it to the appenders. At exit, `Main` prints how many events each source produced, filtered and delivered. Every produced event should be either filtered or delivered.

There are about 800 lines across 13 files. Start from `Main.java`. The reported version of this round used two files, Main and Logger, and the candidate said the hard parts were "quickly locating where to make changes and the ordering relationship between levels."

---

## Problem 0: Orient yourself (budget: 6 min, no code changes)

Write `NOTES.md` with:
1. The path of one `waf` event from `EventGenerator.emit()` to `CountingAppender.append()`, naming every class it passes through.
2. Which code runs on the producer threads and which runs on the dispatcher thread.
3. What `unaccounted` in the summary means and why it should always be 0.
4. How the effective level of `waf.rules` is chosen when only `root` and `waf` have levels set.

## Problem 1: Filter by level (budget: 12 min)

Ops wants to set a minimum level per appender as well as per logger. For example, the console shows WARN and above, while the counter sees everything that passes the loggers.

Add `--console-level LEVEL` to `Main` and implement per-appender thresholds.

Then run:

```bash
./build.sh run --events 20000 --levels root=WARN
./build.sh run --events 20000 --levels root=NOTICE
```

Look closely at the `by level` line. Something is wrong with how levels are compared. Find every place in the code that compares levels, fix them, and add tests that would have caught it.

## Problem 2: Filter by source and tag at runtime (budget: 10 min)

During an incident, the on-call analyst needs to change filters **without restarting**, while all four producer threads keep logging:
- Mute one source (for example `dns`).
- Or show only events tagged `security`.

Add an API for this on `LogManager`. Make it safe to call from another thread mid-run, and explain in `NOTES.md` why it's safe. Add a test that changes the filter while producers are running.

## Problem 3: Bug report (budget: 8 min)

> "The SIEM is sometimes missing the last few hundred events before a service restarts. It doesn't happen every time."

Run `./build.sh run --events 20000` several times and watch `unaccounted total`. Find the root cause, fix it, and add a test that fails before the fix.

Explain what your fix does if an appender is slow or hangs during shutdown.

## Problem 4: Audit requirement (budget: remaining time)

Security policy says events tagged `security` are audit records:
- They must **never** be dropped by level thresholds, by the Problem 2 filters, or because the queue is full.
- They must reach appenders **in the order each source produced them**.

Implement this. Extend the summary to print audit counts per source, and prove with a test that produced equals delivered for audit events under load. In `NOTES.md`, state what you trade away to guarantee it.

---

**Ground rules from candidate debriefs:**
- Have the AI change one file at a time.
- Read every diff. A diff you can't explain counts as not written.
- Put the acceptance criteria in your prompt before you ask for the implementation.
- Finish your tests. Unfinished tests are the most commonly reported rejection reason.
