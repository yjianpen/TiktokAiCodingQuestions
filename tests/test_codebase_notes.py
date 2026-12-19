"""A Go codebase problem's solution/NOTES.md answers the five Task 1 questions, and every file,
function and order it names in backticks exists, so a later fix can't leave it pointing at
code that is gone. `Type.Method()` is a method, `package.Function()` a function in that
package's folder, and `function()` any function or method with that name."""

import re
from pathlib import Path

import pytest

PROBLEMS = Path(__file__).resolve().parents[1] / "problems"
NOTES = sorted(n for n in PROBLEMS.glob("*/solution/NOTES.md") if (n.parents[1] / "go.mod").is_file())
FUNC = re.compile(r"^func (?:\(\w+ \*?(\w+)\) )?(\w+)\(", re.M)  # (receiver type or "", name)


@pytest.mark.parametrize("notes", NOTES, ids=[n.parents[1].name for n in NOTES])
def test_notes_name_real_code(notes):
    problem, text = notes.parents[1], notes.read_text()
    assert re.findall(r"^## (\d)\. ", text, re.M) == list("12345"), "one section per Task 1 question"
    funcs = {(go.parent.name, receiver, name)  # (package folder, receiver type, function name)
             for go in problem.rglob("*.go") if not go.name.endswith("_test.go")
             for receiver, name in FUNC.findall(go.read_text())}
    orders = (problem / "testdata" / "orders.json").read_text()
    missing = []
    for ref in re.findall(r"`([^`\s]+)`", text):
        if re.fullmatch(r"[\w/]+\.(go|json)", ref):
            found = (problem / ref).is_file()
        elif match := re.fullmatch(r"(?:(\w+)\.)?(\w+)\(\)", ref):
            owner, name = match.groups()
            found = any(n == name and (owner is None or  # Type.Method() or package.Function()
                                       (r == owner if owner[0].isupper() else (d, r) == (owner, "")))
                        for d, r, n in funcs)
        elif re.fullmatch(r"[A-Z]{2}-\d{4}", ref):
            found = f'"id": "{ref}"' in orders
        else:
            continue  # not a reference: a value, a status or a message
        if not found:
            missing.append(ref)
    assert not missing, f"{notes.relative_to(PROBLEMS)} names code or orders that don't exist: {missing}"
