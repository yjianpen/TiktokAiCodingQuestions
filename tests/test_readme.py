"""README.md lists every problem as in its problem.toml, and every practice.py command."""

import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import practice  # noqa: E402  (practice.py is a script at the repo root, not a package)

PROBLEM_ROWS = [
    "| {id} | {title} | {kind} | {time_limit_minutes} min | {stages} |".format(**tomllib.loads(toml.read_text()))
    for toml in sorted((ROOT / "problems").glob("*/problem.toml"))
]
COMMAND_LINES = [f"python practice.py {name}" for name in practice.COMMANDS]
FILES_MENTIONED = ["CONTRIBUTING.md", "requirements.txt", "PROMPT.md", "tests/hidden/"]


@pytest.mark.parametrize("text", PROBLEM_ROWS + COMMAND_LINES + FILES_MENTIONED)
def test_readme_mentions(text):
    assert PROBLEM_ROWS, "no problems found"
    assert text in (ROOT / "README.md").read_text()
