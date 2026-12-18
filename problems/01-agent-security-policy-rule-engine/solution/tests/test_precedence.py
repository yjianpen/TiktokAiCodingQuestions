"""Unit tests for the solution's resolve: precedence, ties, the default, and stopping at the first deny."""

import pytest
from policy_engine import Decision
from policy_engine.precedence import resolve

CASES = [
    # matching rules as (id, effect),          default, expected decision,        rules pulled
    ([],                                        "deny",  Decision("deny"),         0),
    ([],                                        "allow", Decision("allow"),        0),
    ([("a", "allow")],                          "deny",  Decision("allow", "a"),   1),  # a match beats the default
    ([("a", "allow"), ("b", "ask")],            "deny",  Decision("ask", "b"),     2),
    ([("a", "ask"), ("b", "allow")],            "deny",  Decision("ask", "a"),     2),
    ([("a", "allow"), ("b", "allow")],          "deny",  Decision("allow", "a"),   2),  # tie: first listed wins
    ([("a", "ask"), ("b", "ask")],              "deny",  Decision("ask", "a"),     2),
    ([("a", "allow"), ("b", "deny"), ("c", "ask")], "allow", Decision("deny", "b"), 2),  # stops at the deny
    ([("a", "deny"), ("b", "deny")],            "allow", Decision("deny", "a"),    1),
]


@pytest.mark.parametrize("rules, default, expected, pulled", CASES)
def test_resolve(rules, default, expected, pulled):
    seen = []
    stream = (seen.append(r) or r for r in ({"id": i, "tool": "*", "effect": e} for i, e in rules))
    assert resolve(stream, default) == expected
    assert len(seen) == pulled, "resolve read more rules than it needed"
