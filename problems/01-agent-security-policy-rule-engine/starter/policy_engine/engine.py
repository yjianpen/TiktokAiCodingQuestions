"""The policy engine. Read PROMPT.md, then implement evaluate.

You may change this class however you like (add fields, methods or helper modules),
as long as `PolicyEngine(policy)` and `engine.evaluate(call)` keep working.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .models import Decision, ToolCall


@dataclass
class PolicyEngine:
    """Decides allow, ask or deny for each tool call, using one policy."""

    policy: dict[str, Any]

    def evaluate(self, call: ToolCall) -> Decision:
        raise NotImplementedError("Implement evaluate: see PROMPT.md")
