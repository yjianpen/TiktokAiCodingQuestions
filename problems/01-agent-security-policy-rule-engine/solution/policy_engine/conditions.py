"""Stage 2: does one "when" condition hold for a call's arguments?"""

from __future__ import annotations

import operator
import re
from collections.abc import Callable
from fnmatch import fnmatchcase
from typing import Any, NamedTuple

from .models import PolicyError


class Operator(NamedTuple):
    """One registry entry: how to test an argument against a condition's value."""

    test: Callable[[Any, Any], Any]
    value_first: bool = False  # call test(value, argument) instead of test(argument, value)
    string_only: bool = False  # never holds for an argument that is not a string


# Registry of operators. Adding one is a row here; holds() itself does not change.
OPERATORS = {
    "equals": Operator(operator.eq),
    "prefix": Operator(str.startswith, string_only=True),
    "glob": Operator(fnmatchcase, string_only=True),  # case-sensitive on every OS
    "regex": Operator(re.search, value_first=True, string_only=True),  # found anywhere
    "in": Operator(operator.contains, value_first=True),
}


def holds(condition: dict[str, Any], args: dict[str, Any]) -> bool:
    """True if args[condition["arg"]] passes condition["op"] against condition["value"].

    Looks the op up in OPERATORS. A missing argument never holds, and a string_only
    operator never holds for an argument that is not a string. An unknown op raises
    PolicyError (stage 3 also rejects it when the policy is loaded).
    """
    name, op, value = condition["arg"], condition["op"], condition["value"]
    if op not in OPERATORS:
        raise PolicyError(f"unknown op {op!r}")
    entry = OPERATORS[op]
    if name not in args or (entry.string_only and not isinstance(args[name], str)):
        return False
    pair = (value, args[name]) if entry.value_first else (args[name], value)
    return bool(entry.test(*pair))
