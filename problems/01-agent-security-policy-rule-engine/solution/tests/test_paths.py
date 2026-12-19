"""Unit tests for the solution's is_under: path containment that resists `..` and look-alike tricks."""

import pytest
from policy_engine.paths import is_under

CASES = [
    # path,                               root,          under? (None = unknown)
    ("/workspace/app.py",                 "/workspace",  True),
    ("/workspace",                        "/workspace",  True),   # the root itself
    ("/workspace/./src//main.py",         "/workspace",  True),
    ("/workspace/../workspace/a",         "/workspace",  True),
    ("/workspace/app.py",                 "/workspace/", True),   # trailing slash on root
    ("/workspace/../etc/passwd",          "/workspace",  False),  # escapes with ..
    ("/workspace/a/../../etc/passwd",     "/workspace",  False),
    ("/workspace/..",                     "/workspace",  False),
    ("/workspace-evil/key",               "/workspace",  False),  # look-alike sibling
    ("/WORKSPACE/app.py",                 "/workspace",  False),  # case-sensitive
    ("//etc/shadow",                      "/etc",        True),   # leading // is still /etc
    ("/anything/at/all",                  "/",           True),
    ("workspace/app.py",                  "/workspace",  None),   # relative: unknown
    ("../etc/passwd",                     "/etc",        None),   # relative: unknown
    ("",                                  "/workspace",  None),
    (None,                                "/workspace",  None),   # not a string: unknown
]


@pytest.mark.parametrize("path, root, expected", CASES)
def test_is_under(path, root, expected):
    assert is_under(path, root) is expected
