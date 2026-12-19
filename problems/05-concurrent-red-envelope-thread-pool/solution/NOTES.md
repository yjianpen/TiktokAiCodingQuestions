# Problem 05 notes

Answers to Problem 0 in `TASKS.md`, about the code as it is on `main`, bugs included.

## 1. The path of one tap

1. **Main thread:** `Main.run()` calls `GrabServer.submit()`, which hands the tap to the pool
   from `Executors.newFixedThreadPool` (a `ThreadPoolExecutor`). The tap waits in the pool's
   unbounded queue, and the main thread moves on to the next tap.
2. **A worker thread** (`pool-1-thread-N`):
   - `EnvelopeService.grab()` looks up the `RedEnvelope` and checks "refunded?", "already
     grabbed?" and "sold out?".
   - `RiskCheck.check()` parks the worker for 0.2 ms.
   - `Splitter.nextShare()` picks the share.
   - `grab` updates the envelope's `remainingFen`, `remainingCount` and `grabbedBy`.
   - `Ledger.credit()` adds the share to the user's balance.
   - The worker returns a `GrabResult` through the tap's future.
3. **Main thread again:** `Main.run()` waits on each future in turn and tallies the results.

Classes on the path: `Main`, `GrabServer`, the JDK's `ThreadPoolExecutor` and `FutureTask`,
`EnvelopeService`, `RedEnvelope`, `RiskCheck`, `Splitter`, `Ledger` and `GrabResult`.

## 2. State that more than one thread touches

| State | Written by | Read by | Protected? |
|---|---|---|---|
| `RedEnvelope.remainingFen`, `remainingCount`, `grabbedBy` (a `HashSet`) | every worker grabbing that envelope | those workers; the sweeper reads `remainingFen` | no |
| `RedEnvelope.refunded` | the sweeper, in `EnvelopeService.refundExpired()` | every worker, in `grab` | no, not even `volatile` |
| `Ledger` balances (a `HashMap`) | workers (shares) and the sweeper (refunds) | the main thread, through `Ledger.total()` at the end | no |
| `EnvelopeService` envelopes map, id counter, `refundedFen`, `grabsHandled` | `create` (main thread), workers, sweeper | all | yes: `ConcurrentHashMap` and `AtomicLong` |
| `Splitter`'s `Random` | every worker | — | yes: `Random` is thread-safe, but every worker contends on it |

The envelope's `id`, `senderId`, `totalFen`, `totalCount` and `expiresAt` are `final` and
set before any other thread sees the envelope, so they're safe.

## 3. What `unaccounted` and `drift` measure

- **`unaccounted`** is money created − paid − refunded, with *paid* summed from the
  `GrabResult`s the workers returned. It checks the envelopes: every fen a sender put in
  should go to exactly one grabber, or back to the sender once.
  - Negative: the same fen was paid twice, for example a refund racing a grab, or two grabs
    taking the last share.
  - Positive: money stuck in an envelope.
- **`drift`** is `Ledger.total()` − (paid + refunded). It checks the wallets: every credit
  the service made should land in a balance. Non-zero means the ledger lost updates.

Both should be 0 because money is conserved. Nothing in this system creates or destroys it;
it only moves.

## 4. Why the tests pass but the run doesn't reconcile

`./build.sh test` checks single-threaded behaviour, which is correct:
- most tests call `EnvelopeService.grab()` directly on one thread, with a zero-latency
  `RiskCheck`;
- `grabThroughServer` sends a single tap through the pool;
- the splitter tests use CNY 100 for 10 people, never a few fen for many people.

The bugs need what the run has: two threads inside the gap between a check and its update,
a credit to the same `HashMap` from two threads, tiny envelopes, and thousands of taps
queued at once. With `--threads 1`, every symptom disappears except `bad shares`. Those come
from `Splitter`'s floating-point arithmetic, not from concurrency.

## Problem 1: envelopes paid more people than they had shares

**Root cause:** `EnvelopeService.grab()` checked "sold out?" and "already grabbed?", then
called the 0.2 ms risk check, then took a share. Other workers passed the same checks during
that gap, so an envelope with 1 share left paid several people. A user's double tap passed
"already grabbed?" twice in the same way.

**Fix:** the risk call runs first, outside any lock. Then, inside one `synchronized (env)`
block, `grab` re-checks all three conditions and takes the share. Only one tap per envelope
is inside the block at a time, and the block makes no remote call. The ledger credit runs
after the block, because the share is already reserved.

| Design | Correctness | Cost |
|---|---|---|
| Lock per envelope (chosen) | Check and update are one step; easy to read | Taps on one hot envelope queue for its lock; with the risk call outside, the block is microseconds long |
| One lock for the whole service, or the risk call inside the lock | Correct | Every grab waits on every other user's risk call: the 300-envelope run took 3.39 s instead of 0.44 s |
| Compare-and-set on an immutable envelope state | No lock, and no thread blocks | The remainder, count and set of grabbers must change together, so every tap copies the state and retries on conflict; harder to read and review |
| Split every share when the envelope is created, then pop from a concurrent queue | Taking a share is a single atomic pop, which scales best | The split is fixed up front, "already grabbed?" still needs its own atomic check, and a refund must drain the queue |

The trade I chose: a lock per envelope is the simplest design that's correct, and the
remaining risk, a very hot envelope, is the "hot envelope" follow-up question.

## Problem 2: balances didn't add up

**Root cause:** `Ledger.credit()` read a balance from a `HashMap`, added the share and wrote
it back. Two workers crediting the same user both read the old balance, and one credit was
lost. Workers also changed the map's structure from several threads at once, which a
`HashMap` doesn't allow.

**Fix:** a `ConcurrentHashMap` and `merge(userId, fen, Long::sum)`. On a
`ConcurrentHashMap`, `merge` reads, adds and writes as one step for that key, and threads
crediting different users don't block each other.

**Why `HashMap.merge` alone wasn't enough:** it's one method call, but it isn't atomic on a
`HashMap`. It still reads, then writes, with nothing stopping another thread in between, and
the map itself isn't safe to change from two threads. Swapping in `HashMap.merge` lost
credits in 20 of 20 test runs. In the simulation, it often threw
`ConcurrentModificationException` instead, which is how this round's design found it.

Other options weighed:
- **`synchronized` on `credit`:** correct, but every credit in the service waits on one lock.
- **A `LongAdder` per user:** faster for a few very hot wallets, but `total()` would no
  longer be a sum taken in one step. A ledger needs exact totals more than it needs that
  speed.

## Problem 3: CNY 0.00 shares

**Root cause:** `Splitter` drew each share as a random `double` up to twice the mean, then
rounded to fen. Nothing kept 1 fen back for each person still to come. In a tiny envelope,
such as 30 fen for 8 people, the early shares could take so much that the remainder fell
below 1 fen per person. Once nothing was left, the next share was still forced up to the 1 fen
minimum, which made the remainder negative, and the last person "takes the rest": 0 fen, or
less. That's why it also happens with
`--threads 1`: it's arithmetic, not a race.

**Fix:** integer fen only. Each share is uniform in `[1, max]`, where `max` is the smaller of
twice the mean (`remainingFen * 2 / remainingCount`) and what's left after keeping 1 fen for
everyone still to come (`remainingFen - (remainingCount - 1)`). The last person takes the
rest, which is now always at least 1 fen, so the shares add up to the total exactly.
`max` is always at least 1, because an envelope holds at least 1 fen per share left.

**Why no floating point:** a `double` can't hold most fen amounts exactly, and every share
rounded is a chance to make or lose a fen. Money stays in whole fen from creation to the
ledger, and is only formatted as yuan for printing.

## Problem 4: the thread pool (size, queue, when full)

**Root cause:** `Executors.newFixedThreadPool` puts work on an unbounded
`LinkedBlockingQueue`. During the rush, taps arrived far faster than 16 workers could
finish them, so the queue grew to about 33,000 waiting taps. Each one held its request in
memory (the out-of-memory), and the last ones waited seconds for a worker (the spinner),
long after the user had given up.

**Fix:** `GrabServer` builds its own `ThreadPoolExecutor`. Every argument:

| Argument | Value | Why |
|---|---|---|
| Core and max size | `threads` (16 in `Main`) | A fixed size. Each tap mostly waits on the remote risk check, not the CPU, so more threads than cores is fine. By Little's law, 16 workers at about 0.2 ms a tap handle about 80 taps per ms. Growing past the core size only happens when the queue is full, which is exactly when more threads would pile more load onto the risk service. |
| Keep-alive | 0 | Never used: with core = max, no worker is ever idle-timed out. |
| Queue | `ArrayBlockingQueue`, `threads × 500` (8,000) | Bounded, so memory is bounded. 500 taps per worker at about 0.2 ms each is about 100 ms of waiting, the most a tap should sit in line before it's better to say BUSY. An array queue allocates once and has no per-item node. |
| When full | `AbortPolicy`, and `submit` answers `BUSY` | See below. |

**Why answer BUSY rather than block or run it on the caller:**
- **Blocking the caller** (waiting for room in the queue) moves the queue into the HTTP
  layer: its threads and connections pile up instead, and the user still sees a spinner.
- **`CallerRunsPolicy`** runs the tap on the request thread, so that thread makes the slow
  risk call itself. Under load, every request thread ends up doing it, and the server stops
  accepting anything, including cheap requests.
- **`BUSY` at once** costs one allocation. The app shows "too many people, try again" and
  backs off, which spreads the rush out. A grab that fails fast is better than one that
  succeeds after the user has given up. `Main` now does the same: on `BUSY` it waits 1 ms
  and taps again.
- **`DiscardPolicy`** is the one to avoid most: `submit` returns a future that never
  completes, so the caller hangs forever.

**Thread names:** `hongbao-grab-1`, `hongbao-grab-2`, and so on, from a thread factory. The
default names (`pool-5-thread-1`) say nothing. During an incident, the first things you look
at are a thread dump (`jstack`) and log lines, which carry the thread name:
- With names, a dump showing every `hongbao-grab-*` thread parked in `RiskCheck.check` says
  at once that grabs are stuck waiting on the risk service, not on a lock.
- Metrics and profilers group by thread name, so the grab pool's CPU and blocking time can
  be told apart from the sweeper's and the HTTP layer's.

**Shutdown:** `close()` stops in three steps.
1. `shutdown`: new taps are rejected, so they answer `BUSY`, but every tap already
   accepted still runs. Those users were told nothing yet, so dropping them would be the
   spinner again.
2. `awaitTermination` for up to 1 s: a full queue drains in about 100 ms, so 1 s covers it with room
   to spare, and a deploy still never hangs on a stuck call.
3. Past the limit, `shutdownNow`: it interrupts the running taps and returns the queued
   ones, which `close()` cancels. Without the cancel, their futures would never complete and
   their callers would wait forever. If the thread calling `close()` is itself interrupted,
   it skips to this step and keeps its interrupt flag set.

## Problem 5: refunds paid twice

**Root cause:** `refundExpired` read `remainingFen`, credited it to the sender and set
`refunded`, without the envelope's lock. `grab` checks `refunded` and takes a share inside
`synchronized (env)`, but a lock only excludes code that takes the same lock. So a grab could
pass "not refunded" and take its share from the same fen the sweeper was refunding: the
sender and the friend were both paid. It's the same check-then-act race as Problem 1, between
a different pair of threads.

**Fix:** `refundExpired` takes the same per-envelope lock. Inside it, it re-checks `refunded`,
takes `remainingFen`, sets it to 0 and sets `refunded`. A grab is now wholly before the refund
(and the refund gets what's left after it) or wholly after (and gets `EXPIRED`). The ledger
credit runs after the lock, as in `grab`, because the amount is already taken from the
envelope.

**Why `remainingFen` is set to 0:** the money has left the envelope, so the envelope should
say so. Anything that reads it later, such as a report or a second sweeper, then sees 0
instead of money that's already been refunded.

## Follow-up questions

### Many servers: grabbing atomically in Redis or MySQL

Once the envelope lives outside one JVM, `synchronized` protects nothing: the check and the
update have to be one operation in the store itself.

- **Redis, shares split in advance (my default for a rush).** When the envelope is created,
  run the splitter once and push every share onto a list. A grab is one Lua script: if the
  user is in the envelope's "grabbed" set, answer `ALREADY_GRABBED`; otherwise pop a share,
  add the user to the set, and return the share. Redis runs a script with nothing else in
  between, so check and take are one step, and it handles tens of thousands of grabs a
  second on one key. Expiry: the refund script pops whatever is left, in the same way.
- **MySQL, one row per envelope.**
  `UPDATE envelope SET remaining_count = remaining_count - 1, remaining_fen = remaining_fen - ? WHERE id = ? AND remaining_count > 0 AND NOT refunded`.
  If it changed one row, the grab won; zero rows means sold out or expired. The `WHERE` is
  the check and the `UPDATE` is the take, done atomically by the row lock. The share must be
  computed from the row's current values, so either split in advance (a `share` table with
  one row per share and `UPDATE ... SET user = ? WHERE envelope = ? AND user IS NULL LIMIT 1`)
  or lock the row with `SELECT ... FOR UPDATE` first.
- **A unique key on (envelope, user)** in the grab record table is the backstop for "already
  grabbed": a double tap that slips past every check above still fails to insert a second
  row, and the transaction rolls back.
- **Usually both:** Redis decides who wins, quickly, and MySQL records it durably, written
  from a queue (see the ledger question below), with the unique key catching any repeat.

### A hot envelope: 10,000 taps a second for 500 people

Reject as early, and as cheaply, as possible. Only about 500 taps can ever win, so almost
every tap is a loser, and losers shouldn't cost a database call.

1. **In the app:** disable the button after one tap, and show "opening..." until the answer
   comes. This removes most double taps before they leave the phone.
2. **At the gateway:** a rate limit per user and per envelope (a token bucket), so a script
   or a stuck client can't flood one key.
3. **In the server, in memory:** a flag per envelope, "sold out", set when the store says so
   and kept for a few seconds. Taps after that are answered `SOLD_OUT` without touching Redis.
   A short-lived local counter of remaining shares can let only, say, twice as many taps
   through as there are shares left.
4. **The store** (the atomic script or `UPDATE` above) makes the final decision for the few
   taps that get this far.
5. **Separate the hot key:** shard envelopes across Redis nodes, so one hot group chat can't
   slow down everyone else's.

**What losers see:** a fast, clear answer: "too late, all grabbed", or "too many people,
try again" for `BUSY`. Never a spinner. A fast "no" is a better experience than a slow "no",
and it frees the server for the taps that can still win.

### The ledger behind a message queue: crediting each share exactly once

Queues deliver at least once, so "exactly once" means **an idempotent consumer**:

- Every grab gets a unique id when it wins (the envelope id plus the user id is already
  unique, because a user wins at most once per envelope).
- The consumer writes the credit and the id in one database transaction: insert into a
  `processed` table with the id as its primary key, and update the balance. If the insert
  fails on the duplicate key, the message was already applied: acknowledge it and do nothing.
- Acknowledge the message only after the transaction commits. If the consumer crashes before
  that, the message comes back and the key makes the retry harmless.
- On the producer side, write "this grab won" and "send this message" in one transaction too
  (an outbox table that a relay publishes from), so a win is never recorded without its
  credit message, or the other way round.
- **Reconcile anyway:** a daily job that checks each envelope's total equals what grabbers got
  plus what the sender got back, the same check as `Main`'s `unaccounted` line. Bugs slip past
  every other mechanism, and money needs a final check.

### Thread pool sizing, and why `Executors` is banned in services

**Formula** (from *Java Concurrency in Practice*):
threads = cores × target CPU use × (1 + wait time / compute time).
- **CPU-bound work** (wait time about 0): about the number of cores, plus one to cover a
  thread that's briefly stalled.
- **I/O-bound work**, like a grab that waits on a remote risk check: many more. If a tap
  spends 0.2 ms waiting and 0.02 ms computing, that's 11 threads a core. Check it against
  Little's law: threads needed = requests a second × seconds each request holds a thread.
  Then measure, because the risk service has its own limit, and more threads only queue
  there instead.

**Why many style guides (Alibaba's Java guide, for example) forbid them:**
- `Executors.newFixedThreadPool` and `newSingleThreadExecutor` use an unbounded
  `LinkedBlockingQueue`. Under overload the queue grows until the process runs out of memory,
  and every queued request waits longer and longer. That's this round's Problem 4.
- `Executors.newCachedThreadPool` allows up to `Integer.MAX_VALUE` threads. Under overload it
  starts a thread per request until the machine runs out of threads or memory.
- Both hide the decisions that matter: queue length, what happens when it's full, and thread
  names. Building a `ThreadPoolExecutor` directly makes the author choose each one, and makes
  the reviewer see them.
