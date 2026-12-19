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
