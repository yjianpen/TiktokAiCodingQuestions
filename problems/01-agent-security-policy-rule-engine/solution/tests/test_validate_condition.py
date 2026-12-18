"""Unit tests for the solution's validate_condition."""

import re

import pytest
from policy_engine import PolicyError
from policy_engine.validate import validate_condition

CASES = [
    # condition,                                                    error message contains (None: valid)
    ({"arg": "cmd", "op": "equals", "value": "ls"},                 None),
    ({"arg": "n", "op": "equals", "value": None},                   None),
    ({"arg": "path", "op": "prefix", "value": "/workspace/"},       None),
    ({"arg": "cmd", "op": "regex", "value": r"rm\s+-rf"},           None),
    ({"arg": "method", "op": "in", "value": ["GET", "HEAD"]},       None),
    ({"arg": "path", "op": "path_under", "value": "/workspace"},    None),
    (["arg", "op", "value"],                                        "must be a dict"),
    ({"op": "equals", "value": "ls"},                               "must have arg, op and value"),
    ({"arg": "cmd", "op": "equals"},                                "must have arg, op and value"),
    ({"arg": "cmd", "value": "ls"},                                 "must have arg, op and value"),
    ({"arg": 1, "op": "equals", "value": "ls"},                     "arg must be a string"),
    ({"arg": "cmd", "op": "matches", "value": "ls"},                "unknown op"),
    ({"arg": "cmd", "op": ["regex"], "value": "ls"},                "unknown op"),  # unhashable op
    ({"arg": "cmd", "op": "prefix", "value": 5},                    "needs a string value"),
    ({"arg": "method", "op": "in", "value": "GET"},                 "needs a list value"),
    ({"arg": "path", "op": "path_under", "value": "workspace"},     "absolute path"),
    ({"arg": "cmd", "op": "regex", "value": "rm ("},                "regex needs a valid regex"),
    ({"arg": "path", "op": "path_under", "value": 5},               "path_under needs a string value"),  # first unmet need
    ({"arg": "cmd", "op": "regex", "value": ["rm"]},                "regex needs a string value"),
]


@pytest.mark.parametrize("condition, error", CASES)
def test_validate_condition(condition, error):
    if error is None:
        assert validate_condition(condition) is None
    else:
        with pytest.raises(PolicyError, match=re.escape(error)):
            validate_condition(condition)
