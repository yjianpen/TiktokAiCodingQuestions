# TiktokAiCodingQuestions

[![tests](https://github.com/yjianpen/TiktokAiCodingQuestions/actions/workflows/tests.yml/badge.svg)](https://github.com/yjianpen/TiktokAiCodingQuestions/actions/workflows/tests.yml)

Practice problems that mimic TikTok's AI coding interview questions. Each problem is a
timed, staged build in Python: read the prompt, write the code, and check it against
visible tests while you work and hidden tests at the end.

## Problems

| ID | Title | Kind | Time | Stages |
|----|-------|------|------|--------|
| 01 | Agent security policy rule engine | build | 60 min | 3 |

## Setup

You need Python 3.11 or newer.

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```

## Practise a problem

```bash
python practice.py list
```

Shows the problems, with their time limits and stages.

```bash
python practice.py start 01
```

Copies the problem's starter to `workspace/<problem>/` and starts the clock. Then read
the problem's `PROMPT.md` and write your code in the workspace. `workspace/` is
git-ignored, so your attempt stays out of commits. To start over, delete that folder.

```bash
python practice.py test 01 --stage 1
```

Runs the visible tests on your workspace: one stage with `--stage N`, or all of them
without it. It prints pytest's failures and a `passed/total` line.

```bash
python practice.py grade 01
```

Runs the visible and the hidden tests and times you against the limit. `Result: PASS`
needs every test passing within the time limit.

A problem can be named by its ID (`01` or `1`) or by part of its folder name (`policy`).

## How a problem is laid out

```
problems/01-agent-security-policy-rule-engine/
├── PROMPT.md        the question, stage by stage
├── problem.toml     id, title, kind, time limit, stages, package, summary
├── starter/         the stub you start from
├── solution/        a reference solution, with its own unit tests
└── tests/           visible tests (test_stage1.py, ...) and hidden tests (tests/hidden/)
```

Each problem's `tests/conftest.py` picks the code under test from `TARGET`:
`workspace`, `starter` or `solution`. With no `TARGET` it uses your workspace if it
exists, and the solution if not. So `python -m pytest` in a fresh clone checks the
reference solutions. Don't read `solution/` or `tests/hidden/` before an attempt.

## Tests and CI

```bash
python -m pytest -q
```

Runs everything: the practice CLI's tests and every problem's tests. CI runs it on every
push and pull request, on Python 3.11 to 3.13, and also checks that each starter still
fails its problem's tests. To add a problem, see [CONTRIBUTING.md](CONTRIBUTING.md).
