"""Stage 2: does one "when" condition hold for a call's arguments?"""

from __future__ import annotations

import re
from fnmatch import fnmatchcase
from typing import Any

from .models import PolicyError

STRING_OPS = {"prefix", "glob", "regex"}


def holds(condition: dict[str, Any], args: dict[str, Any]) -> bool:
    """True if args[condition["arg"]] passes condition["op"] against condition["value"].

    A missing argument never holds, and the string operators (prefix, glob, regex)
    never hold for an argument that is not a string. Checking that a condition is
    well formed is stage 3's job; an unknown op here still raises PolicyError.
    """
    name, op, value = condition["arg"], condition["op"], condition["value"]
    if name not in args:
        return False
    actual = args[name]
    if op in STRING_OPS and not isinstance(actual, str):
        return False
    if op == "equals":
        return actual == value
    if op == "prefix":
        return actual.startswith(value)
    if op == "glob":
        return fnmatchcase(actual, value)
    if op == "regex":
        return re.search(value, actual) is not None
    if op == "in":
        return actual in value
    raise PolicyError(f"unknown op {op!r}")
