# TiktokAiCodingQuestions

[![tests](https://github.com/yjianpen/TiktokAiCodingQuestions/actions/workflows/tests.yml/badge.svg)](https://github.com/yjianpen/TiktokAiCodingQuestions/actions/workflows/tests.yml)

Practice problems that mimic TikTok's AI coding interview questions. Each problem is a
timed, staged build in Python: read the prompt, write the code, and check it against
visible tests while you work and hidden tests at the end.

## Problems

| ID | Title | Kind | Time | Stages |
|----|-------|------|------|--------|
| 01 | Agent security policy rule engine | build | 60 min | 3 |
| 02 | Order validator with dependent rules (DAG) | debug | 60 min | 7 |
| 04 | Log filtering by level | debug | 45 min | 4 |
| 05 | Red envelopes on a thread pool | debug | 45 min | 5 |

## Interview questions 02–05

These come from the TikTok / ByteDance AI coding interview compilation dated 2026-12-18. They're ranked by preparation priority for **Software Engineer – AI Agent Infra, ByteDance Security organization, Round 1 (AI-assisted coding)**. Problem 01 above is the compilation's recommended practice problem. Each folder's `README.md` has the question, its follow-ups, what the report left unspecified, its source and references. No solutions are included.

| # | Question | JD responsibilities it covers | Evidence |
|---|---|---|---|
| 02 | [Order validator with dependent rules (DAG)](problems/02-order-validator-rule-dag/) | Workflow orchestration (a rule DAG); same structure as 01 | Real TikTok problem, second-hand retelling |
| 03 | [How you work with AI coding tools](problems/03-ai-coding-workflow-deep-dive/) | Skills and plugins, cost governance (tokens), evaluation | Confirmed ByteDance, second-hand |
| 04 | [Log filtering by level in an existing codebase](problems/04-log-filtering-by-level/) | Auditing, observability, investigation and triage | First-hand report, company unconfirmed |
| 05 | [Thread pools and concurrency: red envelopes](problems/05-concurrent-red-envelope-thread-pool/) | Backend services, runtime reliability | Confirmed ByteDance, second-hand; only the topic is known |

02, 04 and 05 come with an existing codebase that has planted bugs, plus a `TASKS.md` of timed tasks that starts with reading and summarizing the code. Their test suites pass at the start; the bugs show up when you run the programs or follow the tasks. For 05 only the topic was reported, so its codebase and tasks are simulated around it. 03 is a verbal discussion and stays question-only.

| # | Codebase | Language | Size | Run, from the problem's folder |
|---|---|---|---|---|
| 02 | `ordercheck`: concurrent order validator | Go 1.22+ | ~900 lines | `go test ./...` |
| 04 | `seclog`: multithreaded security logging pipeline | Java 17+ | ~800 lines | `./build.sh test` |
| 05 | `hongbao`: red envelopes grabbed on a thread pool (simulated) | Java 17+ | ~400 lines | `./build.sh test` |

All three use only the standard library and run offline. `python practice.py start 02` (or `04`, `05`) copies the codebase into `workspace/` and starts the clock. Then follow its `TASKS.md`; `python practice.py test 02` runs the codebase's own tests (`go test ./...` or `./build.sh test`) in your workspace.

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
