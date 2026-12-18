"""Unit tests for the solution's tool_matches."""

import pytest
from policy_engine import ToolCall
from policy_engine.matching import tool_matches

CASES = [
    # rule "tool",  call's tool,                 matches?
    ("read_file",  "read_file",                  True),
    ("read_file",  "write_file",                 False),
    ("shell",      "shell_exec",                 False),  # an exact name is not a prefix
    ("read_file",  "Read_File",                  False),  # case-sensitive
    ("*",          "anything",                   True),
    ("mcp__*",     "mcp__github__create_issue",  True),
    ("mcp__*",     "shell",                      False),
    ("MCP__*",     "mcp__github__create_issue",  False),  # globs are case-sensitive too
    ("*_file",     "write_file",                 True),
    ("read_?ile",  "read_file",                  True),
    ("",           "shell",                      False),
]


@pytest.mark.parametrize("pattern, tool, expected", CASES)
def test_tool_matches(pattern, tool, expected):
    assert tool_matches({"id": "r", "tool": pattern, "effect": "allow"}, ToolCall(tool)) is expected
