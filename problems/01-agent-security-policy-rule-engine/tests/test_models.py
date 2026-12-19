"""The shared data types that every stage relies on."""

import dataclasses
import tomllib
from pathlib import Path

import pytest
from policy_engine import EFFECTS, NO_MATCH, Decision, PolicyError, ToolCall

RESERVED = Path(__file__).resolve().parents[1] / "reserved_rule_ids.toml"


def test_models():
    call = ToolCall("read_file", {"path": "/workspace/app.py"})
    assert (call.tool, call.args) == ("read_file", {"path": "/workspace/app.py"})
    assert ToolCall("shell").args == {}
    assert ToolCall("a").args is not ToolCall("b").args, "each call gets its own args dict"
    with pytest.raises(dataclasses.FrozenInstanceError):
        call.tool = "shell"

    assert Decision("deny") == Decision("deny", NO_MATCH) != Decision("deny", None)
    assert NO_MATCH == -1 and type(NO_MATCH) is int, "no match is the integer -1, never a rule's string id"
    reserved = tomllib.loads(RESERVED.read_text())["reserved"]
    assert [(entry["id"], entry["name"]) for entry in reserved] == [(NO_MATCH, "NO_MATCH")]
    assert all(entry["meaning"].strip() for entry in reserved), "every reserved id is explained"
    assert Decision("allow", "read-workspace").rule_id == "read-workspace"

    assert issubclass(PolicyError, ValueError)
    assert EFFECTS == ("allow", "ask", "deny")
