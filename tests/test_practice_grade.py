"""`practice.py grade`: visible and hidden counts, the time against the limit, PASS or FAIL."""

import sys
import time
from pathlib import Path
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import practice  # noqa: E402  (practice.py is a script at the repo root, not a package)

PROBLEM = "01-demo"
TOML = 'id = "01"\ntitle = "Demo"\nkind = "build"\ntime_limit_minutes = 30\nstages = 2\n'
FILES = ["test_stage1.py", "test_stage2.py", "hidden/test_hidden_a.py", "hidden/test_hidden_b.py"]
ALL_PASS = [(9, 9, ""), (5, 5, "")]

CASES = [
    # args,     workspace?, .started (minutes ago), pytest gives,               exit, output contains
    (["01"],    True,       10,                     ALL_PASS,                   0,    "visible tests: 9/9\n  hidden tests:  5/5\n  time:          10 of 30 minutes\nResult: PASS"),
    (["demo"],  True,       30,                     ALL_PASS,                   0,    "30 of 30 minutes\nResult: PASS"),
    (["01"],    True,       31,                     ALL_PASS,                   1,    "31 of 30 minutes, over the limit\nResult: FAIL"),
    (["01"],    True,       None,                   ALL_PASS,                   1,    "unknown (no start time in .started)\nResult: FAIL"),
    (["01"],    True,       "garbage",              ALL_PASS,                   1,    "unknown (no start time in .started)\nResult: FAIL"),
    (["01"],    True,       5,                      [(9, 9, ""), (3, 5, "")],   1,    "hidden tests:  3/5"),
    (["01"],    True,       5,                      [(8, 9, ""), (5, 5, "")],   1,    "visible tests: 8/9"),
    (["01"],    True,       5,                      [(9, 9, ""), (0, 0, "")],   1,    "hidden tests:  0/0"),
    (["01"],    False,      None,                   None,                       1,    "run python practice.py start 01"),
    ([],        True,       None,                   None,                       2,    "usage: python practice.py grade"),
    (["01", "x"], True,     None,                   None,                       2,    "usage: python practice.py grade"),
]


@pytest.mark.parametrize("args, workspace, started, gives, code, text", CASES)
def test_grade_problem(args, workspace, started, gives, code, text, tmp_path, capsys, monkeypatch):
    assert practice.COMMANDS["grade"][0] is practice.grade_problem
    folder = tmp_path / "problems" / PROBLEM
    (folder / "tests" / "hidden").mkdir(parents=True)
    (folder / "problem.toml").write_text(TOML)
    for name in FILES:
        (folder / "tests" / name).write_text("")
    if workspace:
        (tmp_path / "workspace" / PROBLEM).mkdir(parents=True)
    if started is not None:
        stamp = started if isinstance(started, str) else f"{time.time() - started * 60 - 5:.0f}\n"
        (tmp_path / "workspace" / PROBLEM / ".started").write_text(stamp)
    run = mock.Mock(side_effect=gives or [])
    monkeypatch.setattr(practice, "run_pytest", run)
    assert practice.grade_problem(args, tmp_path) == code
    out, err = capsys.readouterr()
    assert text in (out if gives else err)
    tests = folder / "tests"
    expected = [mock.call([tests / "test_stage1.py", tests / "test_stage2.py"], "workspace", tmp_path),
                mock.call([tests / "hidden/test_hidden_a.py", tests / "hidden/test_hidden_b.py"], "workspace", tmp_path)]
    assert run.call_args_list == (expected if gives else [])
