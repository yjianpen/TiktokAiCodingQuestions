"""Stage 3: PolicyEngine(policy) rejects a bad policy with PolicyError when it's built."""

import pytest
from policy_engine import PolicyEngine, PolicyError

RULE = {"id": "r", "tool": "shell", "effect": "deny"}
COND = {"arg": "command", "op": "equals", "value": "ls"}

CASES = [
    # policy,                                                                    valid?
    ({},                                                                         True),
    ({"default": "allow", "rules": [RULE]},                                      True),
    ({"rules": [{**RULE, "when": []}]},                                          True),
    ({"rules": [{**RULE, "when": [COND, {**COND, "op": "in", "value": ["a"]}]}]}, True),
    ({"rules": [{**RULE, "when": [{**COND, "op": "path_under", "value": "/w"}]}]}, True),
    ({"rules": [RULE, {**RULE, "id": "r2"}]},                                    True),
    # policy and rule shape
    (["not", "a", "dict"],                                                       False),
    ({"rules": RULE},                                                            False),  # rules not a list
    ({"rules": ["shell"]},                                                       False),  # rule not a dict
    ({"rules": [{"tool": "shell", "effect": "deny"}]},                           False),  # no id
    ({"rules": [{"id": "r", "effect": "deny"}]},                                 False),  # no tool
    ({"rules": [{**RULE, "id": 7}]},                                             False),  # id not a string
    ({"rules": [RULE, {**RULE, "tool": "http"}]},                                False),  # repeated id
    ({"rules": [{**RULE, "when": COND}]},                                        False),  # when not a list
    # effects
    ({"default": "block"},                                                       False),
    ({"rules": [{**RULE, "effect": "Deny"}]},                                    False),
    ({"rules": [{"id": "r", "tool": "shell"}]},                                  False),  # no effect
    # conditions
    ({"rules": [{**RULE, "when": [{**COND, "op": "matches"}]}]},                 False),  # unknown op
    ({"rules": [{**RULE, "when": [{"op": "equals", "value": "ls"}]}]},           False),  # no arg
    ({"rules": [{**RULE, "when": [{"arg": "command", "op": "equals"}]}]},        False),  # no value
    ({"rules": [{**RULE, "when": [{**COND, "arg": 1}]}]},                        False),  # arg not a string
    ({"rules": [{**RULE, "when": [{**COND, "op": "regex", "value": "("}]}]},     False),  # bad regex
    ({"rules": [{**RULE, "when": [{**COND, "op": "in", "value": "ls"}]}]},       False),  # in needs a list
    ({"rules": [{**RULE, "when": [{**COND, "op": "prefix", "value": 5}]}]},      False),
    ({"rules": [{**RULE, "when": [{**COND, "op": "path_under", "value": "w"}]}]}, False),  # relative root
    ({"rules": [RULE, {**RULE, "id": "r2", "when": [COND, {**COND, "op": "?"}]}]}, False),  # 2nd rule, 2nd cond
]


@pytest.mark.parametrize("policy, valid", CASES)
def test_stage3_validation(policy, valid):
    if valid:
        PolicyEngine(policy)
    else:
        with pytest.raises(PolicyError):
            PolicyEngine(policy)
