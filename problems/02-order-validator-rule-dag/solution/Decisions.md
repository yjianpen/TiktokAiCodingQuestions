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
