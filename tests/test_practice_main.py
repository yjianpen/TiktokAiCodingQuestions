"""practice.main: dispatch through the COMMANDS table, with help and clear errors."""

import operator
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import practice  # noqa: E402  (practice.py is a script at the repo root, not a package)

# Stand-in commands built from existing callables (no new functions): len returns the
# number of words as the exit code, and itemgetter(5) raises IndexError, a LookupError.
FAKE_COMMANDS = {"count": (len, "count the words after it"), "fail": (operator.itemgetter(5), "always fails")}

CASES = [
    # argv,                     exit, stream,   output contains
    (["count"],                 0,    "",       ""),
    (["count", "a", "b", "c"],  3,    "",       ""),
    (["help"],                  0,    "out",    "  count    count the words after it\n"),
    (["--help"],                0,    "out",    "usage: python practice.py <command> [args]"),
    (["-h"],                    0,    "out",    "  fail     always fails\n"),
    ([],                        2,    "err",    "usage: python practice.py <command> [args]"),
    (["nope"],                  2,    "err",    "unknown command 'nope'\n\nusage:"),
    (["fail", "x"],             2,    "err",    "practice.py fail: "),
]


@pytest.mark.parametrize("argv, code, stream, text", CASES)
def test_main(argv, code, stream, text, monkeypatch, capsys):
    monkeypatch.setattr(practice, "COMMANDS", FAKE_COMMANDS)
    assert practice.main(argv) == code
    out, err = capsys.readouterr()
    assert text in {"out": out, "err": err, "": out + err}[stream]
    if stream:  # the other stream stays empty
        assert {"out": err, "err": out}[stream] == ""
