"""Stage 1: settle overlaps between the rules that match one call."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .models import EFFECTS, Decision


def resolve(matching_rules: Iterable[dict[str, Any]], default: str) -> Decision:
    """Decide from the rules that match one call, given in policy order.

    The most restrictive effect wins (deny > ask > allow), and between rules with the
    same effect the first one listed wins. With no matching rule, the default decides
    and rule_id is NO_MATCH (-1). It stops at the first deny, since no later rule can beat it:
    pass a generator and the rules after that deny are never checked.
    """
    best = None
    for rule in matching_rules:
        if rule["effect"] == "deny":
            return Decision("deny", rule["id"])
        if best is None or EFFECTS.index(rule["effect"]) > EFFECTS.index(best["effect"]):
            best = rule
    return Decision(best["effect"], best["id"]) if best else Decision(default)
