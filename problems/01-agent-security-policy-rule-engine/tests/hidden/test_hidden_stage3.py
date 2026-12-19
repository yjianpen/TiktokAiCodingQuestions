"""Hidden edge cases for stage 3. `practice.py grade` runs these; `test` does not."""

import pytest
from policy_engine import Decision, PolicyEngine, PolicyError, ToolCall

UNDER = {"arg": "path", "op": "path_under"}
POLICY = {
    "default": "ask",
    "rules": [
        {"id": "workspace", "tool": "read_file", "effect": "allow", "when": [{**UNDER, "value": "/workspace/"}]},
        {"id": "etc", "tool": "read_file", "effect": "deny", "when": [{**UNDER, "value": "/etc"}]},
        {"id": "anywhere", "tool": "stat", "effect": "allow", "when": [{**UNDER, "value": "/"}]},
        # deny needs both: an unknown path and a False condition must not match
        {"id": "etc-write", "tool": "write_file", "effect": "deny",
         "when": [{**UNDER, "value": "/etc"}, {"arg": "mode", "op": "equals", "value": "w"}]},
        # allow needs both: an unknown path and a True condition must not match
        {"id": "ws-write", "tool": "write_file", "effect": "allow",
         "when": [{**UNDER, "value": "/workspace"}, {"arg": "mode", "op": "equals", "value": "a"}]},
    ],
}

PATHS = [
    # tool,         args,                                     expected
    ("read_file",   {"path": "/workspace"},                   Decision("allow", "workspace")),  # root given as /workspace/
    ("read_file",   {"path": "/workspace/"},                  Decision("allow", "workspace")),
    ("read_file",   {"path": "/workspace/."},                 Decision("allow", "workspace")),
    ("read_file",   {"path": "/etc/../workspace/a"},          Decision("allow", "workspace")),
    ("read_file",   {"path": "/workspace/../../../../etc"},   Decision("deny", "etc")),  # extra .. stop at /
    ("read_file",   {"path": "///etc/passwd"},                Decision("deny", "etc")),
    ("read_file",   {"path": "/workspace\\..\\etc"},          Decision("ask")),  # one name: \ isn't a separator
    ("read_file",   {"path": "/etcetera"},                    Decision("ask")),
    ("read_file",   {"path": ""},                             Decision("deny", "etc")),  # empty: unknown
    ("read_file",   {"path": "~/notes"},                      Decision("deny", "etc")),  # ~ is not expanded
    ("read_file",   {"path": b"/workspace/a.py"},             Decision("deny", "etc")),  # bytes: unknown, not allowed
    ("stat",        {"path": "/"},                            Decision("allow", "anywhere")),
    ("stat",        {"path": "/any/where/../at/all"},         Decision("allow", "anywhere")),
    ("write_file",  {"path": "x", "mode": "a"},               Decision("ask")),  # unknown + False: no deny
    ("write_file",  {"path": "x", "mode": "w"},               Decision("deny", "etc-write")),
    ("write_file",  {"path": "/workspace/x", "mode": "a"},    Decision("allow", "ws-write")),
]

RULE = {"id": "r", "tool": "t", "effect": "deny"}
C = {"arg": "x", "op": "equals", "value": "v"}

BAD_POLICIES = [
    None,
    {"rules": None},
    {"default": ["deny"]},                                     # unhashable default
    {"rules": [{**RULE, "effect": None}]},
    {"rules": [{**RULE, "id": ["r"]}]},                        # unhashable id
    {"rules": [{**RULE, "id": {"r": 1}}, {**RULE}]},
    {"rules": [RULE, {**RULE, "id": "s"}, {**RULE, "tool": "u"}]},  # repeated id, far apart
    {"rules": [{**RULE, "when": ["x"]}]},                      # condition not a dict
    {"rules": [{**RULE, "when": [{**C, "op": None}]}]},
    {"rules": [{**RULE, "when": [{**C, "op": "regex", "value": None}]}]},
    {"rules": [{**RULE, "when": [{**C, "op": "regex", "value": "["}]}]},
    {"rules": [{**RULE, "when": [{**C, "op": "path_under", "value": ""}]}]},
    {"rules": [{**RULE, "when": [{**C, "op": "path_under", "value": ["/etc"]}]}]},
    {"rules": [{**RULE, "when": [{**C, "op": "glob", "value": 3}]}]},
]


@pytest.mark.parametrize("tool, args, expected", PATHS)
def test_hidden_paths(tool, args, expected):
    assert PolicyEngine(POLICY).evaluate(ToolCall(tool, args)) == expected


@pytest.mark.parametrize("policy", BAD_POLICIES)
def test_hidden_validation(policy):
    # PolicyError, never TypeError, KeyError or AttributeError from a malformed policy.
    with pytest.raises(PolicyError):
        PolicyEngine(policy)
