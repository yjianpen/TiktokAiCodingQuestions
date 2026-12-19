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
