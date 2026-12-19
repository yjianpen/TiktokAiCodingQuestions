"""Stage 1: match tools and settle overlaps. Rules here have no "when"."""

import pytest
from policy_engine import Decision, PolicyEngine, ToolCall

KEYS = ("id", "tool", "effect")
LEFT_OUT = object()  # the policy has no "default" key

CASES = [
    # name,                  default,  rules as (id, tool, effect),               tool,          expected
    ("exact name",           "deny",   [("r", "read_file", "allow")],              "read_file",   Decision("allow", "r")),
    ("glob",                 "deny",   [("mcp", "mcp__*", "ask")],                 "mcp__github", Decision("ask", "mcp")),
    ("star matches all",     "allow",  [("all", "*", "deny")],                     "anything",    Decision("deny", "all")),
    ("glob needs a match",   "deny",   [("mcp", "mcp__*", "allow")],               "mcp_x",       Decision("deny")),
    ("case-sensitive",       "deny",   [("r", "shell", "allow")],                  "Shell",       Decision("deny")),
    ("no partial names",     "deny",   [("r", "read", "allow")],                   "read_file",   Decision("deny")),
    ("no match: default",    "ask",    [("r", "shell", "deny")],                   "read_file",   Decision("ask", -1)),
    ("default left out",     LEFT_OUT, [("r", "shell", "allow")],                  "http",        Decision("deny")),
    ("no rules",             "allow",  [],                                         "shell",       Decision("allow")),
    ("deny beats allow",     "allow",  [("a", "*", "allow"), ("d", "shell", "deny")],  "shell",    Decision("deny", "d")),
    ("ask beats allow",      "deny",   [("a", "shell", "allow"), ("q", "*", "ask")],   "shell",    Decision("ask", "q")),
    ("deny beats ask",       "allow",  [("q", "*", "ask"), ("d", "sh*", "deny")],      "shell",    Decision("deny", "d")),
    ("tie: first listed",    "deny",   [("a1", "*", "allow"), ("a2", "shell", "allow")], "shell",  Decision("allow", "a1")),
    ("deny tie: first",      "allow",  [("d1", "shell", "deny"), ("d2", "*", "deny")],   "shell",  Decision("deny", "d1")),
    ("others skipped",       "allow",  [("d", "shell", "deny"), ("q", "http", "ask")],   "read",   Decision("allow")),
]


@pytest.mark.parametrize("name, default, rules, tool, expected", CASES, ids=[c[0] for c in CASES])
def test_stage1(name, default, rules, tool, expected):
    policy = {"rules": [dict(zip(KEYS, r)) for r in rules]}
    if default is not LEFT_OUT:
        policy["default"] = default
    call = ToolCall(tool, {"path": "/workspace/app.py"})  # args don't matter in stage 1
    assert PolicyEngine(policy).evaluate(call) == expected
