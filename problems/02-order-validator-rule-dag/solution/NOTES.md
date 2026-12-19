# Task 1: Read and summarize

Reference answers for [TASKS.md](../TASKS.md), Task 1. Paths are relative to the problem folder;
_Type.Method()_, _package.Function()_ and _function()_ name code in the codebase as it is at the
start.
[tests/test_codebase_notes.py](../../../tests/test_codebase_notes.py) checks that every one of them
still exists.

## 1. Order `US-1002` through `Validate`

`US-1002` (in `testdata/orders.json`) is one USD line item: four sparkler packs, category
`fireworks`.

- `Validator.Validate()` (`internal/validator/validator.go`) holds the read lock for the whole
  call and asks `DAG.TopoLevels()` (`internal/graph/dag.go`) for the levels:
  `[quantity]`, then `[address, prohibited]`, then `[price]`.
- **Level 0:** `quantity` runs in one goroutine. That goroutine calls `Validator.run()`, which
  starts a second goroutine for `QuantityRule.Check()` and waits for it, at most
  `DefaultRuleTimeout` (200 ms). Result: PASS.
- **Level 1:** `address` and `prohibited` each get the same pair of goroutines and run at the
  same time, in no fixed order. `AddressRule.Check()` passes; `ProhibitedItemsRule.Check()`
  fails with `category "fireworks" is prohibited`.
- **Level 2:** `blockingPrereq()` sees that `prohibited` failed, so `Validate` records `price`
  as SKIPPED itself and starts no goroutine for it.
- Waiting on a `sync.WaitGroup` is the barrier between levels. `newReport()`
  (`internal/validator/report.go`) sorts the results by rule ID and sets `Valid` to false;
  `Stats.record()` counts the order.

## 2. Orders, results and the four statuses

An `Order` (`internal/order/order.go`) has one `Currency` for the whole order, a `ShipTo`
address and `Items`. Each item has a SKU, title, category, quantity and a `UnitPrice` in the
currency's minor unit. A rule returns a `Result` (`internal/rules/rule.go`): its rule ID, a
status and messages.

| Status | When |
|---|---|
| PASS | `Check` found nothing wrong |
| FAIL | `Check` found violations; `Messages` lists them |
| SKIPPED | Set by `Validator.Validate()`, not by the rule: a direct prerequisite did not pass |
| ERROR | `PriceRangeRule.Check()` met an unknown currency, or `Validator.run()` timed out or caught a panic |

Two catches in ERROR. No rule reads its `ctx`, so a rule that times out keeps running after its
ERROR is recorded. And `Validator.run()` puts its `recover` in its own goroutine while `Check`
runs in another, so **a rule that panics crashes the whole process** instead of giving ERROR.
TASKS.md doesn't list this bug.

## 3. When a rule is SKIPPED, and unregistered prerequisites

A rule is SKIPPED when any direct prerequisite is FAIL, SKIPPED or ERROR, so skips run down the
chain: in `US-1003` (no items) everything below `quantity` is skipped.

An unregistered prerequisite fails open, silently. `Validator.Register()` calls
`DAG.AddEdge()`, which creates a graph node with no rule behind it. `Validator.Validate()`
passes over that node, so it never gets a result, and `blockingPrereq()` ignores prerequisites
with no result. The dependent rule runs as if the prerequisite had passed, and nothing reports
it. `Validator.Unregister()` has the same effect on a rule's dependents, because
`DAG.RemoveNode()` drops their edges (Task 2).

## 4. A cycle

`Validator.Register()` doesn't check for one. From then on every `Validator.Validate()` call
fails in `DAG.TopoLevels()` with `validator misconfigured: graph: cycle detected`, adds one to
`Stats.Errors` and returns no report. That is every order, including ones the rules in the cycle
would never touch.

The validator returns an error instead of a verdict, so whether it fails open or closed is up to
checkout. If checkout rejects on error, it fails closed: a full checkout outage. If it lets the
order through, it fails open: prohibited items ship. Neither is right for checkout. The bad
rule set should be rejected when it is registered, keeping the current rules (Task 3).

## 5. Prices in USD

`money.ToUSDCents()` (`internal/money/money.go`) converts them. `PriceRangeRule.Check()` calls
it for each unit price and for `Order.Subtotal()`. It assumes:

- **Every currency has two decimal places.** It always divides by 100, but JPY and VND have
  none. `JP-2001`'s ¥9,800 headphones become ¥98.00, which is $0.66 (Task 5). `VN-3001`'s
  65,000,000 VND power bank becomes $26.00 instead of $2,600, so the maximum limits let VND
  orders through 100 times too easily.
- **Rates are fixed** (the `usdPerUnit` table), and the math is in floats, rounded once at the
  end.
- **One currency per order.**
- **Unknown currencies are caught only if the price rule runs.** `money.Supported()` exists but
  nothing calls it, so an order whose price rule is SKIPPED is never checked.
