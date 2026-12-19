# Contributing

## Adding a problem

1. Make a folder `problems/NN-short-name/`, where `NN` is the next free two-digit ID.
2. Add `problem.toml` with these keys: `id` (the same `NN`, as a string), `title`,
   `kind` (such as `build`), `time_limit_minutes`, `stages`, `package` (the Python
   package the candidate writes) and `summary`.
3. Write `PROMPT.md`: the interface, then one section per stage.
4. Add `starter/<package>/` with the interface stubbed out. It must import, and it
   must fail the tests.
5. Add `solution/<package>/` and its unit tests in `solution/tests/`.
6. Add the tests:
   - `tests/conftest.py`: copy problem 01's, which picks the code from `TARGET`.
   - `tests/test_stageN*.py`: the visible tests, named by stage, which `practice.py test --stage N` uses.
   - `tests/hidden/`: the tests used only by `grade`.
7. Add the problem's row to the table in `README.md`. A test checks that the row matches
   `problem.toml`.

A problem can instead be an **existing codebase with planted bugs**, like 02 and 04. It has no
`starter/`; its `problem.toml` has `kind = "debug"`, no `package`, and a
`test_command` (such as `go test ./...`) that passes at the start. It needs a `TASKS.md` of
timed tasks. Reference answers, if any, go in its `solution/` folder. `practice.py start` copies
the whole folder except `solution/`, and CI runs its tests (a `go.mod`
or `build.sh` is picked up automatically).

Then check it: `python -m pytest -q` must pass, and `TARGET=starter python -m pytest -q
problems/NN-short-name` must fail. CI checks both.

## Pull requests

- Keep each PR small: under 150 changed lines and under 3 new functions (test functions
  and lambdas count). Split bigger work into several PRs.
- Every PR ships unit tests, and its description has a "How to test" section with the
  exact commands and the expected result.
- Prefer a table of cases fed to one parametrized test over many test functions.
