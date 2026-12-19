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
