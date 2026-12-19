"""`practice.py test`: pick the visible test files, run them on the workspace, report."""

import sys
from pathlib import Path
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import practice  # noqa: E402  (practice.py is a script at the repo root, not a package)

PROBLEM, CODEBASE = "01-demo", "02-shop"
TOML = 'id = "01"\ntitle = "Demo"\nkind = "build"\ntime_limit_minutes = 30\nstages = 3\n'
CODEBASE_TOML = ('id = "02"\ntitle = "Shop"\nkind = "debug"\ntime_limit_minutes = 45\nstages = 2\n'
                 'test_command = "go test ./..."\n')
GO_TEST = ["go", "test", "./..."]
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
    # a codebase problem: "pytest gives" is now its own command's exit code, or the error it raises
    (["02"],                  True,       0,            0,    GO_TEST,                             "02 go test ./...: passed"),
    (["shop"],                True,       1,            1,    GO_TEST,                             "02 go test ./...: failed (exit 1)"),
    (["02"],                  True,       FileNotFoundError("go"), 1, GO_TEST,                     "cannot run 'go test ./...'"),
    (["02", "--stage", "1"],  True,       None,         2,    None,                                "02 runs its own tests all at once"),
    (["02"],                  False,      None,         1,    None,                                "run python practice.py start 02"),
]


@pytest.mark.parametrize("args, workspace, gives, code, files, text", CASES)
def test_test_problem(args, workspace, gives, code, files, text, tmp_path, capsys, monkeypatch):
    assert practice.COMMANDS["test"][0] is practice.test_problem
    folder = tmp_path / "problems" / PROBLEM
    (folder / "tests" / "hidden").mkdir(parents=True)
    (folder / "problem.toml").write_text(TOML)
    for name in FILES:
        (folder / "tests" / name).write_text("")
    (tmp_path / "problems" / CODEBASE).mkdir()
    (tmp_path / "problems" / CODEBASE / "problem.toml").write_text(CODEBASE_TOML)
    codebase = args[:1] in (["02"], ["shop"])
    workspace_dir = tmp_path / "workspace" / (CODEBASE if codebase else PROBLEM)
    if workspace:
        workspace_dir.mkdir(parents=True)
    run = mock.Mock(return_value=(*(gives if isinstance(gives, tuple) else (0, 0)), "PYTEST OUTPUT\n"))
    command = mock.Mock(side_effect=[gives if isinstance(gives, Exception) else mock.Mock(returncode=gives)])
    monkeypatch.setattr(practice, "run_pytest", run)
    monkeypatch.setattr(practice.subprocess, "run", command)
    assert practice.test_problem(args, tmp_path) == code
    out, err = capsys.readouterr()
    assert text in (out if code == 0 or isinstance(gives, (tuple, int)) else err)
    if codebase or files is None:
        run.assert_not_called()
    if codebase and files:
        command.assert_called_once_with(files, cwd=workspace_dir)
    elif files is None:
        command.assert_not_called()
    else:
        run.assert_called_once_with([folder / "tests" / name for name in files], "workspace", tmp_path)
        command.assert_not_called()
        assert out.startswith("PYTEST OUTPUT\n")
