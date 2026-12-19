"""The solution's policy engine, built up stage by stage."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .conditions import holds
from .matching import tool_matches
from .models import Decision, ToolCall
from .precedence import resolve


@dataclass
class PolicyEngine:
    """Decides allow, ask or deny for each tool call, using one policy."""

    policy: dict[str, Any]

    def evaluate(self, call: ToolCall) -> Decision:
        """Settle the rules that match the call, in policy order.

        A rule matches when its tool matches (stage 1) and every condition in its
        "when" holds (stage 2): conditions filter rules before precedence, which does
        not change. The tool is checked first, so conditions on rules for other tools
        never run. The rules go to resolve as a generator, so matching stops at the
        first deny. A policy with no "default" falls back to deny.
        """
        matching = (
            rule
            for rule in self.policy.get("rules", [])
            if tool_matches(rule, call) and all(holds(c, call.args) for c in rule.get("when", []))
        )
        return resolve(matching, self.policy.get("default", "deny"))
