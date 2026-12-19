"""practice.run_pytest: run tests in a fresh process and count what passed."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import practice  # noqa: E402  (practice.py is a script at the repo root, not a package)

MIXED = "def test_a(): pass\ndef test_b(): pass\ndef test_c(): assert False\n"
PARAMS = "import pytest\n@pytest.mark.parametrize('n', range(4))\ndef test_n(n): assert n < 3\n"
SKIP = "import pytest\ndef test_ok(): pass\n@pytest.mark.skip\ndef test_skipped(): pass\n"
SEES_STARTER = "import os\ndef test_target(): assert os.environ.get('TARGET') == 'starter'\n"
SEES_NO_TARGET = "import os\ndef test_target(): assert 'TARGET' not in os.environ\n"

CASES = [
    # test files,                                  TARGET,     (passed, total)
    ({"test_mixed.py": MIXED},                     None,       (2, 3)),
    ({"test_params.py": PARAMS},                   None,       (3, 4)),
    ({"test_skip.py": SKIP},                       None,       (1, 1)),    # skipped doesn't count
    ({"test_mixed.py": MIXED, "test_p.py": PARAMS}, None,      (5, 7)),    # several paths add up
    ({"test_broken.py": "def oops(:\n"},           None,       (0, 1)),    # import error counts as one
    ({"test_empty.py": ""},                        None,       (0, 0)),    # no tests at all
    ({"test_target.py": SEES_STARTER},             "starter",  (1, 1)),
    ({"test_target.py": SEES_NO_TARGET},           None,       (1, 1)),    # outside TARGET removed
]


@pytest.mark.parametrize("files, target, expected", CASES)
def test_run_pytest(files, target, expected, tmp_path, monkeypatch):
    monkeypatch.setenv("TARGET", "solution")  # must not leak into the run unless asked for
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    passed, total, output = practice.run_pytest(sorted(tmp_path.glob("test_*.py")), target, tmp_path)
    assert (passed, total) == expected, output
