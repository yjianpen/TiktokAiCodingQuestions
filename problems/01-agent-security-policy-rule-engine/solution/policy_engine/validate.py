"""Stage 3: reject a malformed policy before the engine ever uses it."""

from __future__ import annotations

import re
from enum import Flag, auto
from typing import Any

from .models import PolicyError


class Needs(Flag):
    """What an operator needs from a condition's value. Unmet needs are reported in this order."""

    STRING = auto()
    LIST = auto()
    ABSOLUTE_PATH = auto()
    VALID_REGEX = auto()


# Each operator's needs as a bitset. Adding an operator is one row here, not another if.
OPS = {
    "equals": Needs(0),
    "prefix": Needs.STRING,
    "glob": Needs.STRING,
    "regex": Needs.STRING | Needs.VALID_REGEX,
    "in": Needs.LIST,
    "path_under": Needs.STRING | Needs.ABSOLUTE_PATH,
}
MESSAGES = {
    Needs.STRING: "needs a string value",
    Needs.LIST: "needs a list value",
    Needs.ABSOLUTE_PATH: "needs an absolute path",
    Needs.VALID_REGEX: "needs a valid regex",
}


def validate_condition(condition: Any) -> None:
    """Raise PolicyError unless `condition` is a well-formed {"arg", "op", "value"} dict.

    The shape is checked first: a dict with all three keys, a string "arg" and a known
    "op". Then the value's properties are collected as a bitset (`has`), and whatever the
    op needs but the value lacks (`OPS[op] & ~has`) is an error.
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

    needs, has, detail = OPS[op], Needs(0), ""
    if isinstance(value, list):
        has |= Needs.LIST
    if isinstance(value, str):
        has |= Needs.STRING
        if value.startswith("/"):
            has |= Needs.ABSOLUTE_PATH
        if Needs.VALID_REGEX in needs:  # only compile values that are meant to be regexes
            try:
                re.compile(value)
                has |= Needs.VALID_REGEX
            except re.error as exc:
                detail = f" ({exc})"
    unmet = needs & ~has
    if unmet:
        raise PolicyError(f"condition {condition!r}: {op} {MESSAGES[next(iter(unmet))]}{detail}")
