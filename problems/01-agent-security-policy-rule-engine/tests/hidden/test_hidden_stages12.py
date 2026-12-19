"""Hidden edge cases for stages 1 and 2. `practice.py grade` runs these; `test` does not."""

import copy

import pytest
from policy_engine import Decision, PolicyEngine, ToolCall

KEYS = ("id", "tool", "effect", "when")

STAGE1 = [
    # name,                       default, rules as (id, tool, effect),                          tool,        expected
    ("? matches one character",   "deny",  [("r", "read_?ile", "allow")],                         "read_file", Decision("allow", "r")),
    ("[...] character class",     "deny",  [("r", "[rw]*_file", "ask")],                          "write_file", Decision("ask", "r")),
    ("star matches empty name",   "deny",  [("r", "*", "allow")],                                 "",          Decision("allow", "r")),
    ("glob chars in call name",   "allow", [("r", "mcp__x", "deny")],                             "mcp__*",    Decision("allow")),
    ("no rules key at all",       "ask",   None,                                                  "shell",     Decision("ask")),
    ("deny listed last wins",     "allow", [("a", "*", "allow"), ("q", "*", "ask"), ("d", "*", "deny")], "x",  Decision("deny", "d")),
    ("first ask among mixed",     "deny",  [("a1", "*", "allow"), ("q1", "x", "ask"), ("a2", "x", "allow"), ("q2", "*", "ask")], "x",
     Decision("ask", "q1")),
]

C = {"arg": "x", "op": "equals", "value": "v"}  # a condition to vary with {**C, ...}

STAGE2 = [
    # name,                          conditions on one deny rule,                                    args,                 holds?
    ("equals None needs the arg",    [{**C, "value": None}],                                         {"x": None},          True),
    ("equals None, arg missing",     [{**C, "value": None}],                                         {},                   False),
    ("equals is type-strict 1/'1'",  [{**C, "value": 1}],                                            {"x": "1"},           False),
    ("in with non-strings",          [{**C, "op": "in", "value": [1, 2]}],                           {"x": 2},             True),
    ("empty prefix, any string",     [{**C, "op": "prefix", "value": ""}],                           {"x": "anything"},    True),
    ("empty prefix, not a string",   [{**C, "op": "prefix", "value": ""}],                           {"x": 0},             False),
    ("glob * on empty string",       [{**C, "op": "glob", "value": "*"}],                            {"x": ""},            True),
    ("glob negated class",           [{**C, "op": "glob", "value": "[!a]*"}],                        {"x": "abc"},         False),
    ("regex anchors respected",      [{**C, "op": "regex", "value": "^rm"}],                         {"x": "sudo rm -rf"}, False),
    ("regex is case-sensitive",      [{**C, "op": "regex", "value": "rm"}],                          {"x": "RM -rf"},      False),
    ("two conditions, same arg",     [{**C, "op": "prefix", "value": "/w/"}, {**C, "op": "glob", "value": "*.py"}],
                                                                                                     {"x": "/w/a.py"},     True),
    ("two conditions, one fails",    [{**C, "op": "prefix", "value": "/w/"}, {**C, "op": "glob", "value": "*.py"}],
                                                                                                     {"x": "/w/a.sh"},     False),
    ("extra args are ignored",       [C],                                                            {"x": "v", "y": 1},   True),
]


@pytest.mark.parametrize("name, default, rules, tool, expected", STAGE1, ids=[c[0] for c in STAGE1])
def test_hidden_stage1(name, default, rules, tool, expected):
    policy = {"default": default}
    if rules is not None:
        policy["rules"] = [dict(zip(KEYS, r)) for r in rules]
    before = copy.deepcopy(policy)
    assert PolicyEngine(policy).evaluate(ToolCall(tool)) == expected
    assert policy == before, "evaluate must not change the policy"


@pytest.mark.parametrize("name, conditions, args, holds", STAGE2, ids=[c[0] for c in STAGE2])
def test_hidden_stage2(name, conditions, args, holds):
    # A deny rule with these conditions sits after an allow rule for the same tool:
    # deny wins exactly when every condition holds.
    policy = {"default": "ask", "rules": [{"id": "a", "tool": "t", "effect": "allow"},
                                          {"id": "d", "tool": "t", "effect": "deny", "when": conditions}]}
    before = copy.deepcopy(policy)
    call = ToolCall("t", copy.deepcopy(args))
    assert PolicyEngine(policy).evaluate(call) == (Decision("deny", "d") if holds else Decision("allow", "a"))
    assert policy == before and call.args == args, "evaluate must not change the policy or the args"
