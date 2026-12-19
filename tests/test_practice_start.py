"""`practice.py start`: copy the starter into workspace/, note the time, never overwrite."""

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import practice  # noqa: E402  (practice.py is a script at the repo root, not a package)

BUILD, CODEBASE = "01-demo", "02-shop"
FILES = {  # every file of both fake problems; bytecode, build output and answers must not be copied
    f"{BUILD}/problem.toml": 'id = "01"\ntitle = "Demo"\nkind = "build"\ntime_limit_minutes = 30\nstages = 1\n',
    f"{BUILD}/starter/pkg/__init__.py": "STUB = True\n",
    f"{BUILD}/starter/pkg/__pycache__/x.pyc": "stale",
    f"{CODEBASE}/problem.toml": 'id = "02"\ntitle = "Shop"\nkind = "debug"\ntime_limit_minutes = 45\n'
                                'stages = 2\ntest_command = "go test ./..."\n',
    f"{CODEBASE}/TASKS.md": "# Tasks\n",
    f"{CODEBASE}/internal/cart.go": "package internal\n",
    f"{CODEBASE}/out/Main.class": "stale",
    f"{CODEBASE}/solution/NOTES.md": "# Answers\n",
}
BUILD_COPY = ({"pkg/__init__.py": "STUB = True\n"}, ["pkg/__pycache__", "problem.toml"])
CODEBASE_COPY = ({"TASKS.md": "# Tasks\n", "internal/cart.go": "package internal\n"}, ["out", "solution"])

CASES = [
    # args,         workspace there?, exit, stdout or stderr contains,                                  copied, not copied
    (["01"],        False, 0, "Started 01 (Demo): 30 minutes.\nRead problems/01-demo/PROMPT.md",       *BUILD_COPY),
    (["demo"],      False, 0, "then run: python practice.py test 01",                                *BUILD_COPY),
    (["02"],        False, 0, "Started 02 (Shop): 45 minutes.\nRead workspace/02-shop/TASKS.md",      *CODEBASE_COPY),
    (["shop"],      False, 0, "write your code in workspace/02-shop, then run: go test ./...",       *CODEBASE_COPY),
    ([],            False, 2, "usage: python practice.py start <problem>",                            None, None),
    (["01", "02"],  False, 2, "usage: python practice.py start <problem>",                            None, None),
    (["01"],        True,  1, "already exists: keep working there",                                  None, None),
    (["09"],        False, LookupError, "no problem matches '09'",                                   None, None),
]


@pytest.mark.parametrize("args, exists, code, text, copied, absent", CASES)
def test_start_problem(args, exists, code, text, copied, absent, tmp_path, capsys):
    assert practice.COMMANDS["start"][0] is practice.start_problem
    for name, content in FILES.items():
        (tmp_path / "problems" / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "problems" / name).write_text(content)
    workspace = tmp_path / "workspace" / (CODEBASE if copied is CODEBASE_COPY[0] else BUILD)
    if exists:
        workspace.mkdir(parents=True)
        (workspace / "mine.py").write_text("my work\n")
    before = time.time()
    if code is LookupError:
        with pytest.raises(LookupError, match=text):
            practice.start_problem(args, tmp_path)
        assert not (tmp_path / "workspace").exists()
        return
    assert practice.start_problem(args, tmp_path) == code
    out, err = capsys.readouterr()
    assert text in (out if code == 0 else err)
    if code == 0:
        assert {name: (workspace / name).read_text() for name in copied} == copied
        assert not [name for name in absent if (workspace / name).exists()], "no stale files or answers are copied"
        assert before - 1 <= int((workspace / ".started").read_text()) <= time.time() + 1
    elif exists:
        assert [p.name for p in workspace.iterdir()] == ["mine.py"], "an existing workspace is untouched"
    else:
        assert not (tmp_path / "workspace").exists()
