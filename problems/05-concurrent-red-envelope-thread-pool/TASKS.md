# Practice round: `hongbao`, red envelopes on a thread pool

**Time limit: 45 minutes, five problems in sequence.** The report gives only the topic (Java thread pools and concurrency, with Spring Festival red envelopes), so this round is **simulated**: the codebase, its bugs and these problems are ours, built around what interviewers usually ask about this scenario. Don't open the next problem until the current one is done, and expect not to finish all five. Use your own AI coding tool and share your screen.

**Language:** Java 17+, no build tool and no dependencies.

```bash
./build.sh test                                # 9 tests, all passing at the start
./build.sh run                                 # the rush: 1,000 envelopes, 5,000 users, 16 threads
./build.sh run --threads 1 --envelopes 300     # the same rush on a single worker thread
./build.sh run --seed 7 --taps 3 --expiry 50   # other seeds, more double taps, earlier expiry
```

## The system

On Spring Festival eve, senders put money into red envelopes for their group chats, and everyone races to grab a share.

- `EnvelopeService.create()` makes an envelope: a total in fen (1/100 of a yuan), a number of shares and an expiry time. The sender has already paid.
- Every tap is a request. `GrabServer` runs each one on a worker pool, calling `EnvelopeService.grab()`. That checks the envelope, calls `RiskCheck` (an anti-fraud service, about 0.2 ms), asks `Splitter` for the share and credits it in `Ledger`.
- A sweeper thread calls `EnvelopeService.refundExpired()` every few milliseconds. It refunds what is left of each expired envelope to its sender.
- `Main` simulates one day of the rush and then reconciles. Simulated time moves with the requests handled, so runs behave the same on any machine. Every line of its summary that counts a problem should read 0: `oversold`, `double grabs`, `bad shares`, `unaccounted` and `drift`.

There are about 400 lines across 9 files. Start from `Main.java`.

---

## Problem 0: Orient yourself (budget: 5 min, no code changes)

Write `NOTES.md` with:
1. The path of one tap from `Main` to `Ledger.credit()`, naming every class it passes through and the thread each step runs on.
2. Which fields of `RedEnvelope`, and which state in `Ledger`, more than one thread reads or writes, and which threads they are.
3. What `unaccounted` and `drift` measure, and why both should be 0.
4. Why `./build.sh test` passes while `./build.sh run` doesn't reconcile.

## Problem 1: Incident, envelopes pay more people than they have shares (budget: 12 min)

> "On New Year's Eve, a 10-share envelope in our family group paid 11 people, and my uncle got two shares of it by tapping twice."

Run `./build.sh run` and look at `oversold` and `double grabs`. Find the root cause and fix it so both are 0 on every run.

The risk check is a remote call. Your fix must not make every grab in the service wait for one user's risk check. In `NOTES.md`, compare at least two designs, for example:
- a lock per envelope;
- compare-and-set on the envelope's state;
- splitting every share in advance into a queue.

Then say why you chose yours. Add a test that grabs one envelope from many threads at once, and that fails before your fix.

## Problem 2: Finance ticket, balances don't add up (budget: 6 min)

> "The money paid out and the money in user wallets differ by a few hundred yuan after every rush."

Look at `drift`. Fix `Ledger` so it's 0, and add a test that credits from many threads. In `NOTES.md`, say why `HashMap.merge` alone wouldn't have been enough either.

## Problem 3: Customer ticket, "I got CNY 0.00" (budget: 8 min)

> "Tiny envelopes, like 30 fen for 8 people, sometimes give someone CNY 0.00, and once a negative amount."

Look at `bad shares`, including with `--threads 1`. Fix `Splitter` so that:
- every share is at least 1 fen;
- the shares always add up to the total;
- it stays the "double the mean" rule.

Use no floating point: amounts are money. Add a test over many seeds and tiny envelopes.

## Problem 4: Thread pool review (budget: 10 min)

> "During the rush, users tap and see a spinner for seconds. Then the pod runs out of memory."

Look at `peak queue depth` and at how `GrabServer` builds its pool. Replace it with a `ThreadPoolExecutor` you configure yourself, and justify every argument in `NOTES.md`:
- **Size:** how many threads, given that the risk check is a remote call?
- **Queue:** what kind of queue, and how long?
- **Thread names:** what are they, and why do they matter during an incident?
- **When full:** a tap that can't be queued must quickly answer `BUSY` to the user. Why is that better than blocking the caller, or than `CallerRunsPolicy`, here?
- **Shutdown:** `close()` must let accepted taps finish, within a time limit.

Add a test that a saturated server answers `BUSY` instead of queueing without limit.

## Problem 5: Refunds paid twice (budget: remaining time)

> "A sender was refunded CNY 8.20 when his envelope expired. A friend of his also received CNY 8.20 from the same envelope, at the same moment."

Look at `unaccounted`. Make a refund and a grab of the same envelope impossible to interleave, so each fen is paid to exactly one person: a grabber or the sender, once. `unaccounted` must be 0 on every run, including with `--expiry 50`. Add a test that refunds an envelope while other threads grab it, and checks that what was paid plus what was refunded equals its total.

---

## Follow-up questions (discussion, no code)

Interviewers on this topic usually move from one JVM to the real system:

1. **Many servers:** the envelope now lives in Redis or MySQL, not in one JVM's memory. How do you grab atomically there? For example:
   - a Lua script, or popping from a list of shares split in advance;
   - `UPDATE ... SET remaining = remaining - 1 WHERE id = ? AND remaining > 0`;
   - a unique key on (envelope, user).
2. **A hot envelope:** a 500-person group taps 10,000 times a second. Where do you reject early, and what do the losers see?
3. **The ledger behind a message queue:** how do you keep each share credited exactly once if a message is delivered twice?
4. **Thread pool sizing:** your formula for CPU-bound and I/O-bound work. Why do many Java style guides forbid `Executors.newFixedThreadPool` and `newCachedThreadPool` in services?

---

**Ground rules from candidate debriefs:**
- Have the AI change one file at a time.
- Read every diff. A diff you can't explain counts as not written.
- Put the acceptance criteria in your prompt before you ask for the implementation.
- Finish your tests. Unfinished tests are the most commonly reported rejection reason.
