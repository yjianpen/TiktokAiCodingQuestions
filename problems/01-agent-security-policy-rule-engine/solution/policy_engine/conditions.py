"""Stage 2: does one "when" condition hold for a call's arguments?"""

from __future__ import annotations

import operator
import re
from collections.abc import Callable
from fnmatch import fnmatchcase
from typing import Any, NamedTuple

from .models import PolicyError
from .paths import is_under


class Operator(NamedTuple):
    """One registry entry: how to test an argument against a condition's value."""

    test: Callable[[Any, Any], Any]
    value_first: bool = False  # call test(value, argument) instead of test(argument, value)
    string_only: bool = False  # never holds for an argument that is not a string
    can_be_unknown: bool = False  # test returns None for "unknown"; pass that on


# Registry of operators. Adding one is a row here; holds() itself does not change.
OPERATORS = {
    "equals": Operator(operator.eq),
    "prefix": Operator(str.startswith, string_only=True),
    "glob": Operator(fnmatchcase, string_only=True),  # case-sensitive on every OS
    "regex": Operator(re.search, value_first=True, string_only=True),  # found anywhere
    "in": Operator(operator.contains, value_first=True),
    "path_under": Operator(is_under, can_be_unknown=True),  # unknown: unresolvable path
}


def holds(condition: dict[str, Any], args: dict[str, Any]) -> bool | None:
    """True if args[condition["arg"]] passes condition["op"] against condition["value"].

    Looks the op up in OPERATORS. A missing argument never holds, and a string_only
    operator never holds for an argument that is not a string. An unknown op raises
    PolicyError (stage 3 also rejects it when the policy is loaded). For a
    can_be_unknown operator, a None from its test means "unknown" (path_under on a
    path it can't resolve), and holds passes it on so the engine can fail closed.
    Other tests may return None for "no" (re.search), which becomes False.
    """
    name, op, value = condition["arg"], condition["op"], condition["value"]
    if op not in OPERATORS:
        raise PolicyError(f"unknown op {op!r}")
    entry = OPERATORS[op]
    if name not in args or (entry.string_only and not isinstance(args[name], str)):
        return False
    pair = (value, args[name]) if entry.value_first else (args[name], value)
    result = entry.test(*pair)
    return None if result is None and entry.can_be_unknown else bool(result)
