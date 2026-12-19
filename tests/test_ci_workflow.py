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
    "for problem in problems/*/; do",                     # starter: checked problem by problem
    'if TARGET=starter python -m pytest -q "$problem"',
    "exit 1",                                             # a starter that passes fails the build
    "run: python practice.py list",
]


@pytest.mark.parametrize("text", MUST_CONTAIN)
def test_workflow_contains(text):
    assert text in WORKFLOW.read_text()
