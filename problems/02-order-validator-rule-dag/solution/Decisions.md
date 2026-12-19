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

## PR 62: CI runs the Go tests on one CPU

- **Why:** the `codebases` CI job failed at random with `fatal error: concurrent map writes` in
  `Validator.Validate`. That's the data race planted in this problem: rules in the same level
  write to one map from parallel goroutines. Locally, 13 of 100 test processes crashed, each
  running the suite 50 times, so about 1 suite run in 400. PR 61 failed this way on one run and
  passed on another, on the same commit.
- **Fix:** the workflow's Go step sets `GOMAXPROCS=1`. Two goroutines then never run at the same
  instant, so the runtime's map check can't fire: 0 of the same 100 processes crashed.
- **Rejected:** fixing the race here would give away the Task 4 answer, and changing the tests
  would change the question. Re-running CI only hides the failure.
- **Trade-off:** CI no longer runs goroutines in parallel. CI only promises that the codebases
  build and pass their own suites, and `solution-02`'s fixed code passes on one CPU too
  (5 runs in 5). Data races are still found with `go test -race`, which this doesn't change.
- **0 functions:** a 5-line workflow change. The same change went into `solution-04` with PR 61.
