"""`practice.py list`: one aligned line per problem, read from each problem.toml."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import practice  # noqa: E402  (practice.py is a script at the repo root, not a package)

FAKE = {  # folder: problem.toml
    "02-cache": 'id = "02"\ntitle = "LRU cache"\nkind = "debug"\ntime_limit_minutes = 45\nstages = 2\n',
    "01-rules": 'id = "01"\ntitle = "Rule engine"\nkind = "build"\ntime_limit_minutes = 60\nstages = 3\n',
    "notes": "",  # no problem.toml: not a problem
}

CASES = [
    # where,   args,      exit, stdout,                                                        stderr starts with
    ("fake",   [],        0,    "01  Rule engine  build   60 min  3 stages\n"
                                "02  LRU cache    debug   45 min  2 stages\n",                 ""),
    ("fake",   ["all"],   2,    "",                                                            "practice.py list takes no arguments"),
    ("empty",  [],        1,    "",                                                            "no problems found in "),
    ("repo",   [],        0,    "01  Agent security policy rule engine           build   60 min  3 stages\n"
                                "02  Order validator with dependent rules (DAG)  debug   60 min  7 stages\n"
                                "04  Log filtering by level                      debug   45 min  4 stages\n"
                                "05  Red envelopes on a thread pool              debug   45 min  5 stages\n", ""),
]


@pytest.mark.parametrize("where, args, code, out, err", CASES)
def test_list_problems(where, args, code, out, err, tmp_path, capsys):
    problems_dir = practice.PROBLEMS if where == "repo" else tmp_path
    for name, toml in FAKE.items() if where == "fake" else ():
        (tmp_path / name).mkdir()
        if toml:
            (tmp_path / name / "problem.toml").write_text(toml)
    assert practice.list_problems(args, problems_dir) == code
    captured = capsys.readouterr()
    assert captured.out == out and captured.err.startswith(err)
    if where == "repo":  # also through main, as `python practice.py list` runs it
        assert practice.main(["list"]) == 0 and capsys.readouterr().out == out
