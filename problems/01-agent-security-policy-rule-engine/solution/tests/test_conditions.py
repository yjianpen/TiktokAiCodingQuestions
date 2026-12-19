"""Unit tests for the solution's holds: the six condition operators."""

import pytest
from policy_engine import PolicyError
from policy_engine.conditions import OPERATORS, holds

CASES = [
    # op,       value,             args,                          holds? (None = unknown)
    ("equals", "ls",              {"x": "ls"},                   True),
    ("equals", "ls",              {"x": "ls -la"},               False),
    ("equals", 3,                 {"x": 3},                      True),
    ("equals", "ls",              {"other": "ls"},               False),  # missing argument
    ("equals", None,              {},                            False),  # missing is not None
    ("prefix", "/workspace/",     {"x": "/workspace/app.py"},    True),
    ("prefix", "/workspace/",     {"x": "/etc/passwd"},          False),
    ("prefix", "4",               {"x": 42},                     False),  # not a string
    ("glob",   "*.py",            {"x": "app.py"},               True),
    ("glob",   "*.py",            {"x": "app.PY"},               False),  # case-sensitive
    ("glob",   "*",               {"x": None},                   False),  # not a string
    ("regex",  r"rm\s+-rf",       {"x": "sudo rm  -rf /"},       True),   # found anywhere
    ("regex",  r"rm\s+-rf",       {"x": "rm -r build"},          False),
    ("regex",  ".*",              {"x": ["rm", "-rf"]},          False),  # not a string
    ("in",     ["GET", "HEAD"],   {"x": "GET"},                  True),
    ("in",     ["GET", "HEAD"],   {"x": "POST"},                 False),
    ("in",     ["GET", "HEAD"],   {},                            False),  # missing argument
    ("path_under", "/workspace",  {"x": "/workspace/app.py"},    True),
    ("path_under", "/workspace",  {"x": "/workspace/../etc/passwd"}, False),
    ("path_under", "/workspace",  {"x": "app.py"},               None),   # relative: unknown
    ("path_under", "/workspace",  {"x": 7},                      None),   # not a string: unknown
    ("path_under", "/workspace",  {},                            False),  # missing argument
    ("matches", "ls",             {"x": "ls"},                   PolicyError),
]


@pytest.mark.parametrize("op, value, args, expected", CASES)
def test_holds(op, value, args, expected):
    condition = {"arg": "x", "op": op, "value": value}
    if expected is PolicyError:
        with pytest.raises(PolicyError, match="unknown op"):
            holds(condition, args)
    else:
        assert holds(condition, args) is expected


def test_every_operator_is_covered():
    # The registry and the table above must list the same ops, so a new
    # OPERATORS row cannot ship without cases ("matches" is the unknown op).
    assert {case[0] for case in CASES} - {"matches"} == set(OPERATORS)
