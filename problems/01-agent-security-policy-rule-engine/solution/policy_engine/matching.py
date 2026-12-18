"""Stage 1: does a rule's "tool" match the tool a call wants to use?"""

from __future__ import annotations

from fnmatch import fnmatchcase
from typing import Any

from .models import ToolCall


def tool_matches(rule: dict[str, Any], call: ToolCall) -> bool:
    """True if rule["tool"] is the call's tool name, or a case-sensitive glob matching it.

    fnmatchcase covers both: a name with no glob characters only matches itself.
    It is case-sensitive on every platform, unlike fnmatch.fnmatch.
    """
    return fnmatchcase(call.tool, rule["tool"])
