"""The solution's policy engine, built up stage by stage."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .matching import tool_matches
from .models import Decision, ToolCall
from .precedence import resolve


@dataclass
class PolicyEngine:
    """Decides allow, ask or deny for each tool call, using one policy."""

    policy: dict[str, Any]

    def evaluate(self, call: ToolCall) -> Decision:
        """Stage 1: settle the rules whose tool matches the call, in policy order.

        The rules go to resolve as a generator, so matching stops at the first deny.
        A policy with no "default" falls back to deny.
        """
        matching = (rule for rule in self.policy.get("rules", []) if tool_matches(rule, call))
        return resolve(matching, self.policy.get("default", "deny"))
