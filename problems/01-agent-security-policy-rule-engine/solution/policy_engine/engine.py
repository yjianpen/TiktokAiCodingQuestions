"""The solution's policy engine, built up stage by stage."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .conditions import holds
from .matching import tool_matches
from .models import Decision, ToolCall
from .precedence import resolve
from .validate import validate_policy

# What a condition's result must be to count as holding, by the rule's effect. holds gives
# None ("unknown") for a path it can't resolve: fail closed, so unknown can make a deny or
# ask rule match but never an allow rule.
COUNTS_AS_HOLDING = {"allow": {True}, "ask": {True, None}, "deny": {True, None}}


@dataclass
class PolicyEngine:
    """Decides allow, ask or deny for each tool call, using one policy."""

    policy: dict[str, Any]

    def __post_init__(self) -> None:
        """Stage 3: reject a bad policy when the engine is built, not on some later call."""
        validate_policy(self.policy)

    def evaluate(self, call: ToolCall) -> Decision:
        """Settle the rules that match the call, in policy order.

        A rule matches when its tool matches (stage 1) and every condition in its
        "when" holds (stage 2): conditions filter rules before precedence, which does
        not change. The tool is checked first, so conditions on rules for other tools
        never run. An unknown condition counts as holding only where COUNTS_AS_HOLDING
        says, so a path that can't be checked never gets a call allowed. The rules go
        to resolve as a generator, so matching stops at the first deny. A policy with
        no "default" falls back to deny.
        """
        matching = (
            rule
            for rule in self.policy.get("rules", [])
            if tool_matches(rule, call)
            and all(
                holds(c, call.args) in COUNTS_AS_HOLDING[rule["effect"]]
                for c in rule.get("when", [])
            )
        )
        return resolve(matching, self.policy.get("default", "deny"))
