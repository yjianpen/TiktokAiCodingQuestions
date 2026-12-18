"""Stage 3: reject a malformed policy before the engine ever uses it."""

from __future__ import annotations

import re
from typing import Any

from .models import PolicyError

OPS = {"equals", "prefix", "glob", "regex", "in", "path_under"}
STRING_VALUE_OPS = {"prefix", "glob", "regex", "path_under"}


def validate_condition(condition: Any) -> None:
    """Raise PolicyError unless `condition` is a well-formed {"arg", "op", "value"} dict.

    Checks: all three keys present, "arg" is a string, "op" is known, string operators
    and path_under have a string value, path_under's value is absolute, an "in" value
    is a list, and a regex compiles.
    """
    if not isinstance(condition, dict):
        raise PolicyError(f"a condition must be a dict, not {condition!r}")
    missing = sorted({"arg", "op", "value"} - condition.keys())
    if missing:
        raise PolicyError(f"condition {condition!r} is missing {missing}")
    op, value = condition["op"], condition["value"]
    if not isinstance(condition["arg"], str):
        raise PolicyError(f"condition {condition!r}: arg must be a string")
    if not isinstance(op, str) or op not in OPS:
        raise PolicyError(f"condition {condition!r}: unknown op {op!r}")
    if op in STRING_VALUE_OPS and not isinstance(value, str):
        raise PolicyError(f"condition {condition!r}: {op} needs a string value")
    if op == "in" and not isinstance(value, list):
        raise PolicyError(f"condition {condition!r}: in needs a list value")
    if op == "path_under" and not value.startswith("/"):
        raise PolicyError(f"condition {condition!r}: path_under needs an absolute path")
    if op == "regex":
        try:
            re.compile(value)
        except re.error as exc:
            raise PolicyError(f"condition {condition!r}: bad regex: {exc}") from exc
