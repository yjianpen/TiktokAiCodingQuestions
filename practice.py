"""Practice CLI for the problems in problems/: list, start, test and grade them.

The commands arrive in later PRs. This file starts with find_problem, which every
command uses to turn what you type ("01", "1" or part of a name) into a problem folder.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
PROBLEMS = ROOT / "problems"


def find_problem(query: str, problems_dir: Path = PROBLEMS) -> tuple[Path, dict[str, Any]]:
    """Return the one problem folder that `query` names, and its problem.toml.

    A number matches the id that starts the folder name ("1" and "01" both find
    "01-..."); anything else matches part of the folder name, ignoring case. Raises
    LookupError unless exactly one problem matches, naming the candidates.
    """
    folders = sorted(toml.parent for toml in problems_dir.glob("*/problem.toml"))
    text = query.strip().lower()
    if text.isdigit():
        matches = [f for f in folders if f.name.split("-", 1)[0] == text.zfill(2)]
    else:
        matches = [f for f in folders if text and text in f.name.lower()]
    if len(matches) != 1:
        found = f"{len(matches)} problems match" if matches else "no problem matches"
        names = ", ".join(f.name for f in matches or folders) or "none"
        raise LookupError(f"{found} {query!r}; choose one of: {names}")
    return matches[0], tomllib.loads((matches[0] / "problem.toml").read_text())
