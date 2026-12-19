"""`practice.py start`: copy the starter into workspace/, note the time, never overwrite."""

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import practice  # noqa: E402  (practice.py is a script at the repo root, not a package)

PROBLEM = "01-demo"
TOML = 'id = "01"\ntitle = "Demo"\nkind = "build"\ntime_limit_minutes = 30\nstages = 1\n'

CASES = [
    # args,          workspace already there?, exit, stdout or stderr contains
    (["01"],         False,                    0,    "Started 01 (Demo): 30 minutes."),
    (["demo"],       False,                    0,    "then run: python practice.py test 01"),
    ([],             False,                    2,    "usage: python practice.py start <problem>"),
    (["01", "02"],   False,                    2,    "usage: python practice.py start <problem>"),
    (["01"],         True,                     1,    "already exists: keep working there"),
    (["09"],         False,                    LookupError, "no problem matches '09'"),
]


@pytest.mark.parametrize("args, exists, code, text", CASES)
def test_start_problem(args, exists, code, text, tmp_path, capsys):
    assert practice.COMMANDS["start"][0] is practice.start_problem
    starter = tmp_path / "problems" / PROBLEM / "starter"
    (starter / "pkg" / "__pycache__").mkdir(parents=True)
    (starter / "pkg" / "__init__.py").write_text("STUB = True\n")
    (starter / "pkg" / "__pycache__" / "x.pyc").write_bytes(b"stale")
    (tmp_path / "problems" / PROBLEM / "problem.toml").write_text(TOML)
    workspace = tmp_path / "workspace" / PROBLEM
    if exists:
        workspace.mkdir(parents=True)
        (workspace / "mine.py").write_text("my work\n")
    before = time.time()
    if code is LookupError:
        with pytest.raises(LookupError, match=text):
            practice.start_problem(args, tmp_path)
        assert not workspace.exists()
        return
    assert practice.start_problem(args, tmp_path) == code
    out, err = capsys.readouterr()
    assert text in (out if code == 0 else err)
    if code == 0:
        assert (workspace / "pkg" / "__init__.py").read_text() == "STUB = True\n"
        assert not (workspace / "pkg" / "__pycache__").exists(), "stale bytecode must not be copied"
        assert before - 1 <= int((workspace / ".started").read_text()) <= time.time() + 1
    elif exists:
        assert [p.name for p in workspace.iterdir()] == ["mine.py"], "an existing workspace is untouched"
    else:
        assert not workspace.exists()
