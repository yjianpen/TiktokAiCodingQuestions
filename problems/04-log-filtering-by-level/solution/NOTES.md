# Problem 04 notes

Answers to TASKS.md, one section per problem. Problem 0's four questions are sections 1 to 4.

## 1. The path of one `waf` event

On a `waf` producer thread:
1. `EventGenerator.run()` calls `EventGenerator.emit()`, which picks a level and message,
   counts the event as produced, and asks `LogManager.getLogger()` for `waf.edge` or
   `waf.rules`.
2. `Logger.log()` asks `Logger.isEnabled()`, which compares the event's level with
   `Logger.effectiveLevel()`. If it doesn't pass, `LogManager.recordFiltered()` counts it
   and the event goes no further.
3. If it passes, `Logger.log()` takes the next sequence number from `LogManager`, builds a
   `LogEvent` with `LogEvent.builder()` (copying in the fields with `Logger.addFields()`),
   and gathers the appenders with `Logger.collectAppenders()`: its own, then each
   ancestor's (`waf`, then `root`) while the logger is additive.
4. `LogManager.dispatch()` passes the event and its appenders to
   `AsyncDispatcher.submit()`, which puts them on the bounded queue, or counts the event as
   dropped if the queue is full.

On the `seclog-dispatcher` thread:

5. `AsyncDispatcher.loop()` takes it off the queue and `AsyncDispatcher.deliver()` calls
   each appender in turn: `CountingAppender.append()`, which `Main` attached to `root`, and
   `ConsoleAppender.append()` (formatting with `PatternFormatter`) when run with `--console`.

Classes passed through: `EventGenerator`, `LogManager`, `Logger`, `LogEvent`,
`AsyncDispatcher`, `CountingAppender`.

## 2. Which code runs on which thread

| Thread | Runs |
|---|---|
| **Producers:** 4 pool threads, one per source, started by `Main` | `EventGenerator.run()` and everything it calls: logger lookup, the level check, building the event, counting filtered events, and `AsyncDispatcher.submit()` |
| **Dispatcher:** one thread, `seclog-dispatcher` | `AsyncDispatcher.loop()` and `AsyncDispatcher.deliver()`, so every `append()` and the formatting |
| **Main thread** | Parsing flags, `LogManager.configure()`, waiting for the producers, `LogManager.close()` (which stops the dispatcher and closes the appenders), and `Main.printSummary()` |

So level filtering happens on the producer threads, before the queue. Appenders run on one
thread only, so they see events one at a time.

## 3. What `unaccounted` means

For each source, `unaccounted = produced - filtered - delivered`:
- **produced:** counted by `EventGenerator.emit()` before it logs;
- **filtered:** counted by `LogManager.recordFiltered()` when the level check rejects an event;
- **delivered:** counted by `CountingAppender.append()`.

Every event should end up either filtered on purpose or delivered, so it should be 0.
Anything else is an event that vanished without anyone choosing to drop it. It could have
been dropped because the queue was full (that's counted in `pipeline`, but not subtracted
here), left in the queue at shutdown, or lost to an appender error. For security logs, a
vanished event is a missing piece of evidence. That's why the summary reconciles at all.

## 4. How the effective level of `waf.rules` is chosen

`Logger.effectiveLevel()` starts at the logger itself and walks up its parents, returning the
first level that's set:
1. `waf.rules` has no level of its own (`null` means inherit);
2. `waf` has one, so that's the answer. `root` is never consulted.

With `--levels root=INFO,waf=DEBUG`, `waf.rules` is DEBUG. If `waf` were set to `inherit`, the
walk would reach `root` and use its level. `root` always has one, INFO unless configured.
`LogManager.getLogger()` creates `waf` as the parent the first time `waf.rules` is asked for,
so the chain always exists.

The threshold is then compared in `Logger.isEnabled()`, which is where Problem 1 starts.

## Problem 1: levels compare by severity

**Root cause:** `Level` gives each level a severity, but NOTICE (350, between INFO and WARN)
was added last, so it was declared after FATAL. Two places compared levels by declaration
order instead of severity:
- `Logger.isEnabled()` used `compareTo`, which compares enum declaration order. NOTICE
  counted as the most severe level: with `root=WARN` every NOTICE got through, and with
  `root=NOTICE` everything but NOTICE was filtered.
- The summary's `by level` is a `TreeMap` keyed by `Level`, which also sorts by declaration
  order, so it listed NOTICE after FATAL.

`Level.isAtLeast()` was the one place that compared severities, and nothing called it.

**Fix:**
- NOTICE is declared between INFO and WARN, so declaration order is severity order and
  every `compareTo`, sorted map and `EnumMap` agrees with the severities.
- `Logger.isEnabled()` uses `Level.isAtLeast()`, so the threshold check doesn't depend on
  declaration order at all, if a level is ever added in the wrong place again.

**Either change alone would fix the threshold.** Reordering alone makes `compareTo` correct
too, and the test passes with it. I did both: the order fixes every sorted view, and
`isAtLeast` states the intent where the decision is made.

## Problem 1: a threshold per appender

`LogManager.setAppenderLevel()` sets the minimum level one appender receives, by its name, on
top of the loggers' levels. `null` removes it. `LogManager.dispatch()` leaves out the appenders
whose threshold an event doesn't reach before it queues the event.

**An event goes through two filters, in order:**
1. **The logger's level** decides whether the event exists at all. Below it, the event is
   counted as filtered and never built.
2. **Each appender's threshold** decides who receives it. The console can show WARN and above
   while the counter still sees every event that passed the loggers.

That's why an appender threshold doesn't make an event "filtered" in the summary: the event
was still delivered, to the appenders that wanted it.

**From the command line:** `--console-level LEVEL` sets the console's threshold, and implies
`--console`. For example, `./build.sh run --events 20000 --console-level WARN` prints only WARN
and above, while the summary still counts every event that passed the loggers.

**Where the check runs:** on the producer thread, in `LogManager.dispatch()`. Events are
dropped there for appenders that don't want them, before they reach the queue, and the
single dispatcher thread does less work.

## Problem 2: changing filters at runtime

**API:** `LogManager.setFilters()`, given a set of muted sources and an optional tag:
- `setFilters(Set.of("dns"), null)` mutes `dns`;
- `setFilters(Set.of(), "security")` shows only events tagged `security`, from every source;
- `setFilters(Set.of(), null)` clears both.

Each call replaces the whole filter. A filtered event is counted as filtered for its source,
so the summary still reconciles.

**Why it's safe to call while all four producers are logging:**
- **The filter is one immutable object** (a record holding an unmodifiable copy of the set),
  so nobody can change it while a producer is reading it. Changing the filter means building
  a new one.
- **It's published through one `volatile` field.** A write to a `volatile` field is visible to
  every thread that reads it afterwards, with everything that was built before the write. A
  producer can never see a half-built filter.
- **Each event reads the field once** in `LogManager.dispatch()`, then uses that local copy for
  both checks. So an event is judged entirely by the old filter or entirely by the new one,
  never by the new muted set and the old tag.
- **No lock:** producers never wait for the analyst, or for each other. The hot path costs one
  `volatile` read.

**What "takes effect" means:** an event that read the old filter just before the change can
still be delivered just after it. Every event that starts dispatching after `setFilters`
returns sees the new filter. The test checks exactly that, using sequence numbers.

## Problem 3: events lost at shutdown

**Root cause.** `AsyncDispatcher.shutdown()` set `running = false`, interrupted the worker and
waited at most a second. The worker's loop runs only while `running` is true, so it stopped at
the next event, and everything still in the queue was thrown away. It wasn't counted as
dropped either, so it showed up only as `unaccounted`. How much was lost depended on how far
behind the worker was at close, which is why it happened only sometimes: often nothing, but
up to 13,000 of 20,216 events in plain runs, and most of them with `--console`.

**Fix.** `shutdown()` no longer interrupts the worker. It waits for the worker to finish the
event it holds (it exits within one 50 ms poll), then delivers the rest of the queue on the
closing thread. There's a 2-second limit (`DRAIN_LIMIT_MS`) for both steps together. Every
queued event ends up delivered or counted in `dropped_queue_full`, never silently lost.

**Slow or hung appenders during shutdown.**
- **Slow:** the backlog is delivered until the limit runs out, and the rest is counted as
  dropped. `close()` returns about 2 seconds later at most, plus the time of the event being
  delivered when the limit hit.
- **Hung in the worker:** if the worker is still inside an appender when the limit runs out,
  `shutdown()` delivers nothing more. Calling appenders from a second thread at the same time
  would break the promise that appenders see one event at a time. The whole backlog is
  counted as dropped and `close()` returns. The event the worker is stuck on stays in flight:
  it is neither delivered nor dropped, so `unaccounted` shows 1. The worker is a daemon
  thread, so it can't stop the JVM from exiting.
- **Hung on the closing thread:** if an appender hangs while `shutdown()` is delivering the
  backlog, `close()` hangs too. The limit is checked between events, not during one. Guarding
  against that needs the appender itself to time out, or delivery on a thread that can be
  abandoned.

## Problem 4: no filter drops an audit event

Events tagged `security` (`LogManager.AUDIT_TAG`) are audit records. Three places used to be
able to drop one, and each now lets it through:

- **Logger level** (`Logger.log`): an audit event is built and dispatched even below the
  logger's effective level. With `--levels root=ERROR`, 926 events were delivered before and
  5,886 now: the difference is every security event below ERROR.
- **Runtime filters** (`LogManager.dispatch`): a muted source and an "only this tag" filter
  both let audit events through. Muting `dns` hides its noise but not its security events.
- **Appender thresholds** (`LogManager.dispatch`): every appender gets the audit event,
  whatever its threshold. So `--console-level warning` still prints waf's NOTICE security
  events.

**What this trades away:**
- **Levels and filters no longer bound the volume.** An operator can't turn audit events
  down, even during an incident that floods them. The only way to reduce them is at the source.
- **Thresholds mean "at least this level, plus every audit record".** That surprises
  someone who set the console to WARN and sees NOTICE lines. The alternative, marking only
  some appenders as audit sinks, was rejected: the policy says thresholds must never drop an
  audit event, and a per-appender exemption would be easy to forget on a new appender.
- **The tag is the only test.** Anything that tags an event `security` gets this treatment,
  and an event that should be audited but isn't tagged gets none of it.

A full queue could still drop audit events here; see "a full queue drops no audit event" below.

## Problem 4: counting audit events

Two counters, one at each end of the pipeline, keyed by source:

- **Produced:** `EventGenerator.PRODUCED_AUDIT`, counted in the generator next to `PRODUCED`,
  before the event reaches the logger. It's the ground truth: it can't be lost by anything the
  pipeline does.
- **Delivered:** `CountingAppender.auditBySource`, counted when the appender receives the event.

For audit events, these two must be equal. Anything less means an audit record was lost
somewhere in between, and the source says where to look. The summary prints both (below).

## Problem 4: a full queue drops no audit event

`AsyncDispatcher.submit` used to drop any event that found the queue full. Now an audit event's
producer waits for room instead, in 50 ms steps, for as long as the dispatcher runs. Other events
are still dropped, so a flood of debug logging can't slow a request thread down.

**Order per source.** Each source logs from one thread, and that thread waits until its audit
event is queued before it logs the next one. The queue is first-in, first-out, and one worker
delivers it, so each source's audit events arrive in the order it produced them. Nothing
reorders them: there is no retry list or second queue.

**What this trades away:**
- **Latency for the producer.** A request thread that logs an audit event while the queue is
  full now blocks until the worker makes room. If an appender is slow, that slowness reaches
  the service's own requests. This is the main cost: before, logging never blocked.
- **Fairness.** Waiting audit producers compete for each free slot with the other producers, so
  under heavy load non-audit events can be dropped more often. (Not measured.)
- **No guarantee during shutdown.** Once `close()` starts, a waiting audit producer stops
  waiting and its event is counted as dropped. Holding shutdown open for it could hang `close()`.
- **Not on the worker thread.** If an appender logs an audit event, the worker must not wait:
  it is the only thread that empties the queue, so it would wait forever. Its audit events are
  dropped (and counted) when the queue is full.
- **Only in memory.** The queue lives in the process, so a crash still loses what is queued.
  Surviving a crash would need writing audit events to disk before returning, which costs far more.

## Problem 4: audit counts in the summary

The summary table has two more columns, and one more total:

```
source   produced  filtered  delivered  unaccounted  audit  audit lost
auth        20000     13906       6094            0   2000           0
dns         20000     17970       2030            0    209           0
edr         20000     15956       4044            0    615           0
waf         20000     11952       8048            0   3062           0
...
unaccounted total: 0
audit lost total: 0
```

- `audit`: audit events the source produced (`EventGenerator.PRODUCED_AUDIT`).
- `audit lost`: of those, how many never reached the counting appender. The policy says this is
  always 0. It's printed anyway, so a broken guarantee shows up in every run, by source.

**Problem 4, end to end:** no level, threshold or filter drops an audit event; a full queue makes
its producer wait instead; shutdown delivers or counts what's queued; and the summary proves it
per source.
