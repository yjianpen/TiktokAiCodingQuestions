"""The CI workflow runs the checks the README promises. Plain text checks, so no YAML library is needed."""

from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "tests.yml"

MUST_CONTAIN = [
    "  push:\n",                                          # every push
    "  pull_request:\n",                                  # and every pull request
    "contents: read",                                     # read-only token
    'python-version: ["3.11", ',                          # oldest Python with tomllib comes first
    "uses: actions/checkout@v4",
    "uses: actions/setup-python@v5",
    "run: pip install -r requirements.txt",
    "TARGET: solution\n        run: python -m pytest -q\n",  # solution: whole suite, hidden tests included
    "for starter in problems/*/starter/; do",             # starter: checked problem by problem,
    'problem=$(dirname "$starter")',                      #   only where there is a starter
    "uses: actions/setup-go@v5",
    'go-version: "1.22"',                                 # the Go codebases' minimum
    "for module in problems/*/go.mod; do",                # every Go codebase
    "go vet ./... && go test -race ./...)",              # solution-02: problem 02's race is fixed
    "uses: actions/setup-java@v4",
    'java-version: "17"',                                 # the Java codebases' minimum
    "for build in problems/*/build.sh; do",               # every Java codebase
    "./build.sh test)",
    'if TARGET=starter python -m pytest -q "$problem"',
    "exit 1",                                             # a starter that passes fails the build
    "run: python practice.py list",
]


@pytest.mark.parametrize("text", MUST_CONTAIN)
def test_workflow_contains(text):
    assert text in WORKFLOW.read_text()
