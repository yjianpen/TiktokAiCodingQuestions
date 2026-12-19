"""`practice.py test`: pick the visible test files, run them on the workspace, report."""

import sys
from pathlib import Path
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import practice  # noqa: E402  (practice.py is a script at the repo root, not a package)

PROBLEM = "01-demo"
TOML = 'id = "01"\ntitle = "Demo"\nkind = "build"\ntime_limit_minutes = 30\nstages = 3\n'
FILES = ["test_models.py", "test_stage1.py", "test_stage3_a.py", "test_stage3_b.py", "hidden/test_stage1_h.py"]
ALL = ["test_models.py", "test_stage1.py", "test_stage3_a.py", "test_stage3_b.py"]

CASES = [
    # args,                   workspace?, pytest gives, exit, files run,                           output contains
    (["01"],                  True,       (9, 9),       0,    ALL,                                 "01 all stages: 9/9 passed"),
    (["demo", "--stage", "3"], True,      (4, 4),       0,    ["test_stage3_a.py", "test_stage3_b.py"], "01 stage 3: 4/4 passed"),
    (["01", "--stage", "1"],  True,       (1, 2),       1,    ["test_stage1.py"],                  "01 stage 1: 1/2 passed"),
    (["01"],                  True,       (0, 0),       1,    ALL,                                 "0/0 passed"),
    (["01"],                  False,      None,         1,    None,                                "run python practice.py start 01"),
    (["01", "--stage", "4"],  True,       None,         2,    None,                                "has stages 1 to 3, not 4"),
    (["01", "--stage", "0"],  True,       None,         2,    None,                                "has stages 1 to 3, not 0"),
    (["01", "--stage", "x"],  True,       None,         2,    None,                                "usage: python practice.py test"),
    (["01", "--stage"],       True,       None,         2,    None,                                "usage: python practice.py test"),
    (["01", "-s", "1"],       True,       None,         2,    None,                                "usage: python practice.py test"),
    ([],                      True,       None,         2,    None,                                "usage: python practice.py test"),
]


@pytest.mark.parametrize("args, workspace, gives, code, files, text", CASES)
def test_test_problem(args, workspace, gives, code, files, text, tmp_path, capsys, monkeypatch):
    assert practice.COMMANDS["test"][0] is practice.test_problem
    folder = tmp_path / "problems" / PROBLEM
    (folder / "tests" / "hidden").mkdir(parents=True)
    (folder / "problem.toml").write_text(TOML)
    for name in FILES:
        (folder / "tests" / name).write_text("")
    if workspace:
        (tmp_path / "workspace" / PROBLEM).mkdir(parents=True)
    run = mock.Mock(return_value=(*(gives or (0, 0)), "PYTEST OUTPUT\n"))
    monkeypatch.setattr(practice, "run_pytest", run)
    assert practice.test_problem(args, tmp_path) == code
    out, err = capsys.readouterr()
    assert text in (out if gives else err)
    if files is None:
        run.assert_not_called()
    else:
        run.assert_called_once_with([folder / "tests" / name for name in files], "workspace", tmp_path)
        assert out.startswith("PYTEST OUTPUT\n")
