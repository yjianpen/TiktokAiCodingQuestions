"""Stage 3: reject a malformed policy, or one of its conditions, before the engine uses it."""

from __future__ import annotations

import re
from enum import Flag, auto
from typing import Any

from .models import EFFECTS, PolicyError


class Needs(Flag):
    """What an operator needs from a condition's value, checked in this order."""

    STRING = auto()
    LIST = auto()
    ABSOLUTE_PATH = auto()
    VALID_REGEX = auto()


# Each operator's needs as a bitset. Adding an operator is one row here.
OPS = {
    "equals": Needs(0),
    "prefix": Needs.STRING,
    "glob": Needs.STRING,
    "regex": Needs.STRING | Needs.VALID_REGEX,
    "in": Needs.LIST,
    "path_under": Needs.STRING | Needs.ABSOLUTE_PATH,
}

# Registry of shape checks on the whole condition, run in order: each may rely on the ones before.
SHAPE_CHECKS = [
    (lambda c: isinstance(c, dict), "must be a dict"),
    (lambda c: {"arg", "op", "value"} <= c.keys(), "must have arg, op and value"),
    (lambda c: isinstance(c["arg"], str), "arg must be a string"),
    (lambda c: isinstance(c["op"], str) and c["op"] in OPS, "has an unknown op"),
]

# Registry of value checks, one per need. A check fails by returning False or raising re.error.
VALUE_CHECKS = {
    Needs.STRING: (lambda v: isinstance(v, str), "needs a string value"),
    Needs.LIST: (lambda v: isinstance(v, list), "needs a list value"),
    Needs.ABSOLUTE_PATH: (lambda v: v.startswith("/"), "needs an absolute path"),
    Needs.VALID_REGEX: (lambda v: re.compile(v) is not None, "needs a valid regex"),
}


def validate_condition(condition: Any) -> None:
    """Raise PolicyError unless `condition` is a well-formed {"arg", "op", "value"} dict.

    Walks SHAPE_CHECKS, then the VALUE_CHECKS for each need of the condition's op, in
    Needs order (so STRING is confirmed before a check that calls string methods).
    The first failing check names the problem.
    """
    for check, problem in SHAPE_CHECKS:
        if not check(condition):
            raise PolicyError(f"condition {condition!r} {problem}")
    op = condition["op"]
    for need in OPS[op]:
        check, problem = VALUE_CHECKS[need]
        try:
            passed = check(condition["value"])
        except re.error:
            passed = False
        if not passed:
            raise PolicyError(f"condition {condition!r}: {op} {problem}")


def validate_policy(policy: Any) -> None:
    """Raise PolicyError for the first problem in `policy`; return None if it is valid.

    Each rule is checked against a table of (passed, problem) rows, in order. The rows
    are worked out up front from `fields`, which is {} for a rule that is not a dict,
    so no row can crash on a malformed rule. `ids` is a list, not a set, so an
    unhashable id is reported instead of raising TypeError. Then each condition in
    the rule's "when" goes through validate_condition.
    """
    if not isinstance(policy, dict) or not isinstance(policy.get("rules", []), list):
        raise PolicyError(f"policy {policy!r} must be a dict whose rules are a list")
    if policy.get("default", "deny") not in EFFECTS:
        raise PolicyError(f"default {policy['default']!r} is not one of {EFFECTS}")
    ids: list[Any] = []
    for rule in policy.get("rules", []):
        fields = rule if isinstance(rule, dict) else {}
        rule_id, when = fields.get("id"), fields.get("when", [])
        checks = [
            (isinstance(rule, dict), "must be a dict"),
            (isinstance(rule_id, str) and isinstance(fields.get("tool"), str),
             "needs a string id and tool"),
            (rule_id not in ids, "repeats the id of an earlier rule"),
            (fields.get("effect") in EFFECTS, f"needs an effect from {EFFECTS}"),
            (isinstance(when, list), "needs a list for when"),
        ]
        for passed, problem in checks:
            if not passed:
                raise PolicyError(f"rule {rule!r} {problem}")
        ids.append(rule_id)
        for condition in when:
            validate_condition(condition)
