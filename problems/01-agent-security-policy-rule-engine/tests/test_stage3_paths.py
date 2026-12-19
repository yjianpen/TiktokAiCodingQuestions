"""Stage 3: path_under blocks path tricks, and an unresolvable path fails closed."""

import pytest
from policy_engine import Decision, PolicyEngine, ToolCall

POLICY = {
    "default": "ask",
    "rules": [
        {"id": "read-workspace", "tool": "read_file", "effect": "allow",
         "when": [{"arg": "path", "op": "path_under", "value": "/workspace"}]},
        {"id": "no-etc", "tool": "read_file", "effect": "deny",
         "when": [{"arg": "path", "op": "path_under", "value": "/etc"}]},
        {"id": "git-dir-ask", "tool": "write_file", "effect": "ask",
         "when": [{"arg": "path", "op": "path_under", "value": "/workspace/.git"}]},
        {"id": "write-workspace", "tool": "write_file", "effect": "allow",
         "when": [{"arg": "path", "op": "path_under", "value": "/workspace"}]},
        {"id": "list-workspace", "tool": "list_dir", "effect": "allow",  # the only list_dir rule
         "when": [{"arg": "path", "op": "path_under", "value": "/workspace"}]},
    ],
}

CASES = [
    # tool,         path argument (... = left out),  expected
    ("read_file",   "/workspace/app.py",              Decision("allow", "read-workspace")),
    ("read_file",   "/workspace/./src//main.py",      Decision("allow", "read-workspace")),
    ("read_file",   "/workspace",                     Decision("allow", "read-workspace")),
    ("read_file",   "/workspace/../etc/passwd",       Decision("deny", "no-etc")),
    ("read_file",   "//etc/shadow",                   Decision("deny", "no-etc")),
    ("read_file",   "/workspace-evil/key",            Decision("ask")),  # look-alike: default
    ("read_file",   "/WORKSPACE/app.py",              Decision("ask")),  # case-sensitive
    ("read_file",   "../../etc/passwd",               Decision("deny", "no-etc")),  # unknown: fail closed
    ("read_file",   "app.py",                         Decision("deny", "no-etc")),  # unknown, even if harmless
    ("read_file",   5,                                Decision("deny", "no-etc")),  # not a string: unknown
    ("read_file",   ...,                              Decision("ask")),  # missing: no rule matches
    ("write_file",  "/workspace/.git/config",         Decision("ask", "git-dir-ask")),
    ("write_file",  "/workspace/app.py",              Decision("allow", "write-workspace")),
    ("write_file",  ".git/config",                    Decision("ask", "git-dir-ask")),  # unknown: ask, not allow
    ("list_dir",    "/workspace/src",                 Decision("allow", "list-workspace")),
    ("list_dir",    "src",                            Decision("ask")),  # unknown never allows: default
]


@pytest.mark.parametrize("tool, path, expected", CASES)
def test_stage3_paths(tool, path, expected):
    args = {} if path is ... else {"path": path}
    assert PolicyEngine(POLICY).evaluate(ToolCall(tool, args)) == expected
