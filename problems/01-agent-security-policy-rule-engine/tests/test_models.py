"""The shared data types that every stage relies on."""

import dataclasses

import pytest
from policy_engine import EFFECTS, Decision, PolicyError, ToolCall


def test_models():
    call = ToolCall("read_file", {"path": "/workspace/app.py"})
    assert (call.tool, call.args) == ("read_file", {"path": "/workspace/app.py"})
    assert ToolCall("shell").args == {}
    assert ToolCall("a").args is not ToolCall("b").args, "each call gets its own args dict"
    with pytest.raises(dataclasses.FrozenInstanceError):
        call.tool = "shell"

    assert Decision("deny") == Decision("deny", None)
    assert Decision("allow", "read-workspace").rule_id == "read-workspace"

    assert issubclass(PolicyError, ValueError)
    assert EFFECTS == ("allow", "ask", "deny")
