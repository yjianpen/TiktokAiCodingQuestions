# Practice round: `ordercheck`, an e-commerce order validator

**Time limit: 60 minutes.** Use your own AI coding tool and share your screen, as in the real round. Work through the tasks in order.

**Language:** Go 1.22+, standard library only. ByteDance's backend is mostly Go.

```bash
go test ./...                                   # passes at the start
go run ./cmd/ordercheck                         # validates testdata/orders.json against testdata/rules.json
```

## The system

The checkout service sends every order to `ordercheck` before payment. Rules check:
- Item quantities
- The shipping address
- Prohibited items, globally and per destination country
- The price range, in USD

Rules depend on each other: there's no point checking the price of an order that contains fireworks. `Validator` stores those dependencies as a DAG in `internal/graph` and runs each dependency level in parallel.

The rules admin endpoint (not included) calls `Register` and `Unregister` while checkout traffic is flowing.

This is the real reported problem from TikTok's e-commerce logistics team, set in an existing codebase of about 900 lines across seven packages.

---

## Task 1: Read and summarize (budget: 10 min)

Don't change code. In `NOTES.md`, answer each question with file and function references:

1. Walk `testdata/orders.json` order `US-1002` through `Validate`. Which rules run, in which goroutines, and in what order?
2. What does an order look like, and what does a rule return? List the four statuses and when each happens.
3. When is a rule `SKIPPED`? What happens if its prerequisite **isn't registered at all**?
4. What happens to *every* order if someone registers rules that form a cycle? Is that fail-open or fail-closed, and is it the right failure mode for checkout?
5. Where do prices get converted to USD, and what does the code assume about currencies?

## Task 2: Delete a rule and reconnect the graph (budget: 12 min)

This is the follow-up candidates actually got. Today `Unregister` removes the rule and all of its edges.

New requirement: **when a rule is deleted, its prerequisites become the new prerequisites of the rules that depended on it.**

Example with `testdata/rules.json`: after `Unregister("prohibited")`, `price` must depend on `quantity`.

Decide, write down and test:
- Deleting a rule with no prerequisites.
- Deleting a rule that has several dependents.
- A dependent that already depends on an inherited prerequisite. There should be no duplicate edges.

## Task 3: Validate the graph when rules are registered (budget: 10 min)

The brief never said what happens with cycles or unknown prerequisites, so you must decide. Move both checks to `Register` time, so a bad rule set can't reach checkout:
- **Cycles:** reject, and leave the validator unchanged.
- **A prerequisite that isn't registered:** your call. Reject it, or allow it with an explicit, documented semantics. Don't keep today's silent behavior.

Error messages must name the rules involved.

## Task 4: Production incident (budget: 8 min)

> "Checkout pods crash a few times a day with `fatal error: concurrent map writes` inside `validator.Validate`. It started after we parallelized rule levels."

Reproduce it with `go test -race ./...`, find the cause, and fix it without giving up the parallelism. The race detector must come back clean.

## Task 5: Customer ticket (budget: 8 min)

> "Japanese customers can't buy anything cheaper than about ¥15,000. The error says the price is below the $1.00 minimum. Our ¥9,800 headphones were rejected."

Run the CLI and look at order `JP-2001`. Find the root cause, fix it for every affected currency (not just JPY), and add a test.

## Task 6: New rule (if time allows)

`new_account_limit`: accounts younger than 30 days may not place orders over $500 (in USD, after conversion). It must depend on `price`. Add the type to the factory, add it to `testdata/rules.json`, and add a test for each side of the boundary.

## Task 7: Tests (always save time for this)

One test per decision from Tasks 2–6. The last thing you run should be a clean `go test -race ./...`.

---

**Ground rules from candidate debriefs:**
- Have the AI change one file at a time.
- Read every diff. A diff you can't explain counts as not written.
- Put the acceptance criteria in your prompt before you ask for the implementation.
