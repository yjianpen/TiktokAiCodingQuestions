"""Stage 2: argument conditions filter rules before stage 1's precedence."""

import pytest
from policy_engine import Decision, PolicyEngine, ToolCall

POLICY = {
    "default": "deny",
    "rules": [
        {"id": "read-workspace", "tool": "read_file", "effect": "allow",
         "when": [{"arg": "path", "op": "prefix", "value": "/workspace/"}]},
        {"id": "read-secrets", "tool": "read_file", "effect": "deny",
         "when": [{"arg": "path", "op": "glob", "value": "*.env"}]},
        {"id": "ls", "tool": "shell", "effect": "allow",
         "when": [{"arg": "command", "op": "equals", "value": "ls"}]},
        {"id": "git-ask", "tool": "shell", "effect": "ask",
         "when": [{"arg": "command", "op": "prefix", "value": "git "}]},
        {"id": "no-force-push", "tool": "shell", "effect": "deny",
         "when": [{"arg": "command", "op": "regex", "value": r"git push .*--force"}]},
        {"id": "safe-http", "tool": "http_request", "effect": "allow",
         "when": [{"arg": "method", "op": "in", "value": ["GET", "HEAD"]},
                  {"arg": "url", "op": "prefix", "value": "https://"}]},
        {"id": "mcp-ask", "tool": "mcp__*", "effect": "ask"},  # no "when": tool alone
        {"id": "empty-when", "tool": "list_dir", "effect": "allow", "when": []},
    ],
}

CASES = [
    # tool,           args,                                              expected
    ("read_file",     {"path": "/workspace/app.py"},                     Decision("allow", "read-workspace")),
    ("read_file",     {"path": "/workspace/.env"},                       Decision("deny", "read-secrets")),
    ("read_file",     {"path": "/etc/passwd"},                           Decision("deny")),
    ("read_file",     {},                                                Decision("deny")),  # missing arg
    ("read_file",     {"path": 42},                                      Decision("deny")),  # not a string
    ("shell",         {"command": "ls"},                                 Decision("allow", "ls")),
    ("shell",         {"command": "ls -la"},                             Decision("deny")),  # equals is exact
    ("shell",         {"command": "git status"},                         Decision("ask", "git-ask")),
    ("shell",         {"command": "git push origin main --force"},       Decision("deny", "no-force-push")),
    ("shell",         {"command": "sudo git push --force"},              Decision("deny", "no-force-push")),
    ("http_request",  {"method": "GET", "url": "https://example.com"},   Decision("allow", "safe-http")),
    ("http_request",  {"method": "POST", "url": "https://example.com"},  Decision("deny")),
    ("http_request",  {"method": "GET", "url": "http://example.com"},    Decision("deny")),  # every condition
    ("mcp__github",   {"anything": 1},                                   Decision("ask", "mcp-ask")),
    ("list_dir",      {},                                                Decision("allow", "empty-when")),
    ("write_file",    {"path": "/workspace/app.py"},                     Decision("deny")),  # tool must match
]


@pytest.mark.parametrize("tool, args, expected", CASES)
def test_stage2(tool, args, expected):
    assert PolicyEngine(POLICY).evaluate(ToolCall(tool, args)) == expected
