"""Data types shared by the engine and its tests. You do not need to change this file."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

EFFECTS = ("allow", "ask", "deny")  # least to most restrictive
NO_MATCH = -1  # rule_id when no rule matched; explained in reserved_rule_ids.toml


@dataclass(frozen=True)
class ToolCall:
    """A tool call an agent wants to make, such as read_file(path="/workspace/app.py")."""

    tool: str
    args: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Decision:
    """The engine's answer. rule_id is NO_MATCH (-1) when the policy's default decided."""

    effect: str
    rule_id: str | int = NO_MATCH


class PolicyError(ValueError):
    """Raised when a policy is invalid."""
