# Decisions

How each PR's choices were made, and what they cost. Newest last.

## PR 35: Task 1 answers

- **Where answers live: `solution/` inside the problem folder.** It matches 01's layout and keeps
  answers next to the code they explain. The cost: `start` copies codebase problems whole, so
  PR 34 had to make it skip `solution/` first. A top-level `solutions/` folder needed no `start`
  change but splits a problem across two places.
- **A test checks the notes' references, not their prose.** Answers name code in backticks, and
  `tests/test_codebase_notes.py` fails when one no longer exists, so Tasks 2–6 can't leave the
  notes stale. It can't tell whether an answer is right; that stays with review.
- **Go functions are found with a regex, not Go's parser.** The Python test then needs no Go
  toolchain. The cost: a signature the regex doesn't match, such as a generic receiver
  (`Stack[T]`), reads as missing. That fails loudly, and this codebase has none.
- **Cycles: "it's checkout's call", not "fail-open" or "fail-closed".** The validator returns an
  error, not a verdict, so either label would claim more than the code shows.
- **IDR keeps two decimal places.** ISO 4217 gives it two, though prices are usually whole
  rupiah. Only JPY and VND are named as wrong; Task 5 decides IDR.
- **The panic bug is reported though `TASKS.md` doesn't list it.** It answers question 2 (when
  ERROR happens) and was checked by running a panicking rule.

## PR 36: Task 2, `DAG.RemoveNodeReconnect`

- **Fixes go on the `solution-02` branch, not in a copy on `main`.** Each fix PR then shows only
  its real change, and `main` keeps the buggy codebase your workspace starts from. The cost:
  `main`'s tests never run the fixed code (each PR into `solution-02` runs them), and
  `solution-02` has to merge `main` in when `main` changes. A 1,100-line copy on `main` was
  rejected as too large to review.
- **A new method instead of changing `RemoveNode`.** `RemoveNode` keeps its meaning and its test,
  and the next PR decides where reconnection is used. The cost: two ways to remove a node.
- **Every prerequisite to every dependent: O(P × D) edges.** Only the removed node's direct
  neighbours change; no search is needed and no cycle can appear. An edge that a dependent
  could already reach by another path is still added: removing those would need a
  reachability search for no gain in ordering.
- **No duplicate edges, no error for a missing node.** Edges are sets, so this holds already;
  the table test pins it. Removing a missing node does nothing, as `RemoveNode` does.

## PR 37: Task 2, `Unregister` reconnects

- **Every `Unregister` reconnects; there's no option to drop edges.** The requirement says
  "when a rule is deleted", with no exceptions, and a flag would let a caller run a dependent
  ahead of a prerequisite again. The cost: a caller that wants the old behaviour must
  unregister the dependents too.
- **The graph changes; each rule's own `Prereqs()` list doesn't.** `Validate` reads ordering
  from the graph only, and rules are immutable values. The cost: after deleting `prohibited`,
  `price.Prereqs()` still says `[prohibited]` while the graph says `[quantity]`;
  `Validator.Prereqs()` is the one to trust.
- **Re-registering a deleted rule doesn't restore its old dependents' edges.** `Register` adds
  only the new rule's own prerequisites, as before. Rebuilding the rule set from config does
  restore them.
- **The test checks behaviour, not just edges.** An order with no items must still skip `price`
  (it passed after a plain delete), and the deleted rule must leave both the rule list and the
  graph.

## PR 38: Task 3, `Register` rejects unregistered prerequisites

- **Reject, rather than allow with defined behaviour.** The other option was to treat a missing
  prerequisite as "not passed", so its dependents are SKIPPED until it is registered. That
  fails closed, but on every order and only at checkout time. Rejecting fails once, at
  registration, with a message, and Task 1 showed what silence costs. The cost: rules must be
  registered prerequisites first. `rules.json` already is; the batch method planned next
  accepts any order.
- **Check before changing anything.** Nothing is added until every prerequisite is found, so an
  error leaves the validator as it was, with no rollback code.
- **A rule that depends on itself is just a missing prerequisite.** It isn't registered yet, so
  no special case is needed. The cost: the message says "not registered", not "cycle".
- **No cycle can form through `Register` now.** A new rule depends only on existing rules, and
  nothing depends on it yet, so no explicit cycle check is needed here. Cycles become possible
  again only when several rules arrive at once, which the planned `RegisterAll` checks.
- **Only the first missing prerequisite is reported.** Simpler, and the fix is the same. The cost:
  a rule with two missing prerequisites takes two rounds.
- **`Validate`'s branch for graph nodes with no rule stays.** It can't be reached now, but removing
  it would touch a third function in this PR.

## PR 39: Task 3, `DAG.FindCycle`

- **Reuse `TopoLevels`, then walk back through what it left out.** Every left-over node has a
  left-over prerequisite, so the walk must repeat a node, and the repeat is a cycle. The other
  option was a three-colour DFS. Both are O(V+E); this one needs no recursion and no helper,
  so a deep graph can't overflow the stack and the PR stays within its function limit. The
  cost: it reads less like the textbook DFS.
- **Return one cycle, not all of them.** One is enough to reject a rule set and to name the rules
  to fix; listing every cycle is a harder problem. The cost: fixing one cycle can reveal another.
- **A closed path in edge order, starting at the alphabetically first node.** `[a b a]` reads as
  "a runs before b, which runs before a", and the same graph always gives the same message,
  whatever order map iteration takes. The cost: a rotation step after the walk.
- **Only prerequisites that were left out are followed.** A prerequisite that `TopoLevels` did
  place can't be on a cycle; following one would stop the walk at a node with no way back.

## PR 40: Task 3, `Validator.RegisterAll`

- **A batch method, so a rule set can arrive in any order.** One rule at a time, a
  prerequisite must already exist, so a config file has to list rules prerequisites first and
  a cycle can't even be expressed. A batch can contain one, and this is where Task 3's "reject
  cycles" actually applies.
- **All or nothing.** A half-registered rule set could run some rules without the ones meant to
  guard them. The cheap checks (duplicates, missing prerequisites) run before anything
  changes. The cycle check needs the edges in the graph, so they are added and, on a cycle,
  removed again.
- **Undo by removing the batch's nodes, not by copying the graph.** Every new edge ends at a new
  rule, so removing the new nodes restores the old graph exactly. A copy would cost O(V+E) on
  every call and a clone method. The cost: this relies on that invariant, which the test
  checks by comparing the graph's size with the rule list.
- **The whole call holds the write lock.** `Validate` never sees the batch's edges before they
  are checked, even briefly. The cost: checkout waits for the batch, which is O(V+E).
- **`Register` stays separate.** It could become `RegisterAll(r)`, but that would change a third
  function in this PR. The two share their error messages.

## PR 41: Task 3, `config.Load` uses `RegisterAll`

- **The whole file goes through one `RegisterAll`.** A rules file can list rules in any order,
  and a cycle in it is caught and named before the validator exists, so a bad file can't
  reach checkout. Registering one at a time would reject a valid file just for its order.
- **Build every rule first, then register.** A typo in a rule's type is reported before any
  graph check runs. The cost: one problem per run; a file with several is fixed in rounds.
- **Every error starts with the file's path, including build errors.** An operator sees which
  file to fix. The errors are wrapped with `%w`, so `errors.Is` and `errors.As` still work.
  The cost: longer messages, and the build error's text changed.
- **The test writes temporary files instead of adding to `testdata/`.** Each case's JSON sits
  next to what it expects. The cost: JSON inside Go strings. One check still loads the real
  `testdata/rules.json`.
- **No reloading a live validator.** `Load` builds a new one. Swapping the rules of a running
  validator would need a replace-all method; nothing asks for it yet.

## PR 42: Task 4, the data race in `Validate`

- **Each rule's goroutine writes its own slot; only the caller touches the map.** The slots are
  copied into `results` after `wg.Wait()`, so the map is never shared. The rules in a level
  still run in parallel, as the incident requires.
- **Slots over a mutex or a channel.** A mutex keeps the map shared, and every access, including
  the read in `blockingPrereq`, must remember the lock. A channel is the idiomatic Go handoff and
  needs no `WaitGroup`, but it keys results by the ID the rule returns unless (id, result)
  pairs are sent, and receiving the wrong count blocks forever. Slots were chosen because they
  read most plainly to someone new to Go. The cost: an index per rule and a `launched` list.
- **Results are keyed by the caller's rule ID**, `level[i]`, as before (`r.ID()`), never by the
  ID inside the result a rule returns.
- **The test runs one level of 20 rules, 50 times.** On the old code it fails even without
  `-race` (`fatal error: concurrent map writes`); with `-race` it reports the race. What it
  can't show is that rules still run in parallel: that would need a rule type that blocks,
  and so another function. Parallelism is kept by construction, since the `go` statement is
  unchanged.
- **3 functions** (`Validate`, its goroutine closure and the test), one over the limit, with the
  user's permission.

## PR 43: Task 4, CI runs `go test -race` on `solution-02`

- **Only on `solution-02`.** `main` keeps the buggy codebase, where `-race` fails on purpose, so
  its workflow stays as it is. The cost: the two branches' workflows differ, and merging
  `main` into `solution-02` may conflict on this line; keep `-race` when it does.
- **`-race` for every Go codebase, not just problem 02.** It is the only Go codebase, and a new
  one should be race-free by the time its fixes reach this branch. The cost: tests run several
  times slower under the race detector (about a second each here).
- **Plain `go test` is no longer run separately.** `-race` runs the same tests, with checks on
  top. The race detector can only report races that actually happen during a run; the
  20-rule test from PR 42 makes sure one would.

## PR 44: Task 4, a panicking rule gives ERROR instead of crashing

- **The `recover` moves into the goroutine that calls `Check`.** `recover` only stops a panic
  in its own goroutine, so the old one in `run` never fired, and a panic in `Check` killed the
  process. Another option was to recover in `Validate`'s per-rule goroutine. That's the wrong
  goroutine too, because `Check` runs one level deeper.
- **The panic is sent on `done` as an ERROR result** carrying `panic: <value>`, so `Validate`
  treats it like any other ERROR: its dependents are SKIPPED. Recovering without sending
  would make `run` wait for the timeout and report "timed out", which hides the cause.
- **`done` keeps its buffer of 1.** Exactly one send happens, either `Check`'s result or the
  panic's ERROR. If `run` has already given up on the timeout, that send doesn't block, so the
  goroutine still exits.
- **`run` drops its named result.** Nothing in `run` writes it from a deferred function any
  more.
- **The test calls `run` directly, with a nil order.** `QuantityRule.Check` panics on
  `o.Items`, so no new rule type, and no extra `Check` method, is needed. `Validate` can't
  take a nil order, because its report reads `o.ID`. The cost: the test doesn't show
  dependents being SKIPPED. That follows from ERROR going through the same path as before.
- **4 functions** (`run`, its goroutine closure, the deferred `recover` closure moved into
  that goroutine, and the test), one more than planned, with the user's permission: `recover`
  only works from a deferred function.

## PR 45: Task 5, currency conversion in integers, with each currency's decimal places

- **The root cause:** `ToUSDCents` divided every amount by 100, so it assumed every currency
  has 2 decimal places. JPY and VND have none, so ¥9,800 was read as ¥98.00, or $0.66, and
  `JP-2001` failed the $1.00 minimum. A VND price came out 100 times too small the same way.
- **No float64.** The user ruled it out for money: "float64 is dangerous in monetization".
  Each rate is now an integer: billionths of a US dollar per minor unit. The conversion is one
  multiply and one rounded divide. The other option, a float rate plus a decimal-places
  table, was the smaller diff, but its rounding happens out of sight inside the float maths.
- **Decimal places are folded into the rate,** so there's no separate table to keep in step:
  a currency is either in `usdPerUnit` with both facts or not supported at all. The cost: a
  rate's comment has to say which unit it's per, and the fx-sync job must write these units.
- **Billionths, not millionths:** IDR's rate per sen is $0.00000063, which is 630 billionths
  but not a whole number of millionths. Billionths still leave room for amounts up to about
  £7 billion per conversion.
- **IDR keeps 2 decimals,** as ISO 4217 says, although rupiah prices are whole in practice.
  The test data has no IDR order. If checkout sends whole rupiah, change its rate to 63,000.
- **Rounding is half away from zero,** as `math.Round` did, so results only change where the
  old code was wrong.
- **Overflow is an error,** not a wrong number. `PriceRangeRule` already turns a conversion
  error into ERROR.
- **The map keeps its name, `usdPerUnit`,** so `Supported()` is unchanged and the PR stays
  at 2 functions (`ToUSDCents` and its test). Its comment gives the new units.
- **The CLI now reports `6 orders, 4 invalid`:** `JP-2001` is valid. `VN-3001` is still
  invalid for a lithium battery, and its price would now pass at $2,600.00.

## PR 46: Task 6, the `NewAccountLimitRule` type

- **The boundaries follow the wording.** "Younger than 30 days" means an account exactly 30
  days old is no longer limited (`AccountAgeDays >= 30` passes), and "over $500" means a
  subtotal of exactly $500.00 is allowed (`total > MaxOrderUSD` fails). The test has a case
  on each side of both.
- **The limit applies to the subtotal,** quantity times unit price, converted with PR 45's
  integer `ToUSDCents`, so ¥74,628 ($500.01) fails and ¥74,626 ($499.99) passes. Taxes
  and shipping aren't in the order model.
- **The account age is checked first.** An established account passes without converting
  anything, so the rule adds no new way for an old customer's order to fail. A new account
  with an unknown currency gets ERROR, not PASS, like `PriceRangeRule`. In practice it's
  SKIPPED before that, since the rule will depend on `price`, which reports that ERROR.
- **Both limits are fields, not constants** (`MinAccountAgeDays`, `MaxOrderUSD` in
  cents), so `rules.json` sets them as it does for the other rules. A zero `MaxOrderUSD`
  means "new accounts can't order anything", not "no limit". The factory in the next PR
  should reject a missing value instead of reading it as 0.
- **The rule isn't wired in yet.** The factory case and the `rules.json` entry come in
  the next PR, which keeps each PR at 2 functions (`Check` and its test here).

## PR 47: Task 6, `new_account_limit` in the factory and `rules.json`

- **`rules.json` gets `new_account_limit`, depending on `price`,** as the task asks, with
  `min_account_age_days: 30` and `max_order_usd_cents: 50000`. Depending on `price` means
  an order with an unknown currency or an out-of-range price is SKIPPED here instead of
  reported twice.
- **The factory rejects bad values instead of reading them as 0.** Both parameters must be
  present, whole numbers and non-negative. The other rule types default a missing number to
  0. For this rule, 0 would block every new account, so a typo should stop the config from
  loading instead. The error names the rule.
- **float64 appears only as the JSON number.** `encoding/json` decodes numbers into `any` as
  float64, as for the other rules. The factory checks each one is whole before it becomes an
  `int` or `money.Money`, so no fraction of a cent gets in. Decoding with `json.Number`
  would avoid float64 entirely, but would change every rule's parameters, so it's left for
  a later PR.
- **The test builds the real `testdata/rules.json` entry** as well as hand-written specs, so
  it catches a wrong prerequisite or a limit written in dollars instead of cents.
  `config.TestLoad` already loads the whole file, which fails without the factory case.
- **The CLI output gains a `new_account_limit` line per order** and still ends with
  `6 orders, 4 invalid`: no test order is both under 30 days old and over $500. The ID is
  wider than the CLI's 12-character column, so its line is misaligned. That's cosmetic, and
  fixing it would mean changing a third function.
- **2 functions:** `Build` (one new case) and its test. The test writes its maps out in
  full instead of using a helper closure, which would have been a third.
