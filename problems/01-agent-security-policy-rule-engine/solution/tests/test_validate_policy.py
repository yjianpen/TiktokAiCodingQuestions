"""Unit tests for the solution's validate_policy."""

import re

import pytest
from policy_engine import PolicyError
from policy_engine.validate import validate_policy

LS = {"arg": "cmd", "op": "equals", "value": "ls"}

CASES = [
    # policy,                                                                 error message contains (None: valid)
    ({},                                                                      None),  # deny, no rules
    ({"default": "allow", "rules": []},                                       None),
    ({"rules": [{"id": "a", "tool": "*", "effect": "ask"}]},                  None),
    ({"rules": [{"id": "a", "tool": "shell", "effect": "deny", "when": []}]}, None),
    ({"rules": [{"id": "a", "tool": "shell", "effect": "allow", "when": [LS]},
                {"id": "b", "tool": "shell", "effect": "deny"}]},             None),
    ([{"id": "a"}],                                                           "must be a dict whose rules are a list"),
    ({"rules": {"id": "a"}},                                                  "must be a dict whose rules are a list"),
    ({"default": "block"},                                                    "default 'block' is not one of"),
    ({"default": None},                                                       "default None is not one of"),
    ({"rules": ["shell"]},                                                    "rule 'shell' must be a dict"),
    ({"rules": [{"tool": "shell", "effect": "deny"}]},                        "needs a string id and tool"),
    ({"rules": [{"id": "a", "effect": "deny"}]},                              "needs a string id and tool"),
    ({"rules": [{"id": 5, "tool": "shell", "effect": "deny"}]},               "needs a string id and tool"),
    ({"rules": [{"id": ["a"], "tool": "shell", "effect": "deny"}]},           "needs a string id and tool"),  # unhashable
    ({"rules": [{"id": "a", "tool": ["shell"], "effect": "deny"}]},           "needs a string id and tool"),
    ({"rules": [{"id": "a", "tool": "shell", "effect": "deny"},
                {"id": "a", "tool": "http", "effect": "allow"}]},             "repeats the id of an earlier rule"),
    ({"rules": [{"id": "a", "tool": "shell"}]},                               "needs an effect from"),
    ({"rules": [{"id": "a", "tool": "shell", "effect": "Allow"}]},            "needs an effect from"),
    ({"rules": [{"id": "a", "tool": "shell", "effect": "deny", "when": LS}]},  "needs a list for when"),
    ({"rules": [{"id": "a", "tool": "shell", "effect": "deny",
                 "when": [LS, {"arg": "cmd", "op": "matches", "value": "ls"}]}]}, "unknown op"),
]


@pytest.mark.parametrize("policy, error", CASES)
def test_validate_policy(policy, error):
    if error is None:
        assert validate_policy(policy) is None
    else:
        with pytest.raises(PolicyError, match=re.escape(error)):
            validate_policy(policy)
