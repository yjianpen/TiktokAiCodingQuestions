"""practice.find_problem: turn "01", "1" or part of a name into one problem folder."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import practice  # noqa: E402  (practice.py is a script at the repo root, not a package)

FAKE = ["01-alpha-beta", "02-alpha-gamma", "10-delta"]

CASES = [
    # query,      where,   folder found, or the start of the LookupError
    ("01",        "fake",  "01-alpha-beta"),
    ("1",         "fake",  "01-alpha-beta"),
    ("10",        "fake",  "10-delta"),            # not "01" or "1..." by prefix
    (" 2 ",       "fake",  "02-alpha-gamma"),      # spaces ignored
    ("beta",      "fake",  "01-alpha-beta"),
    ("GAMMA",     "fake",  "02-alpha-gamma"),      # case ignored
    ("alpha",     "fake",  "2 problems match"),    # ambiguous
    ("03",        "fake",  "no problem matches"),
    ("zeta",      "fake",  "no problem matches"),
    ("",          "fake",  "no problem matches"),  # empty never matches everything
    ("01",        "repo",  "01-agent-security-policy-rule-engine"),
    ("policy",    "repo",  "01-agent-security-policy-rule-engine"),
]


@pytest.mark.parametrize("query, where, expected", CASES)
def test_find_problem(query, where, expected, tmp_path):
    problems_dir = practice.PROBLEMS
    if where == "fake":
        problems_dir = tmp_path
        for name in FAKE:
            (tmp_path / name).mkdir()
            (tmp_path / name / "problem.toml").write_text(f'id = "{name[:2]}"\n')
    if "match" not in expected:
        folder, meta = practice.find_problem(query, problems_dir)
        assert (folder.name, meta["id"]) == (expected, expected[:2])
    else:
        with pytest.raises(LookupError, match=expected):
            practice.find_problem(query, problems_dir)
