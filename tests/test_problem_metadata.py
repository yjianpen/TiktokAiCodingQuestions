"""Every problem.toml is valid. A build problem (with a starter/) has a package and a
PROMPT.md covering each stage; a codebase problem has a TASKS.md and its own test command."""

import tomllib
from pathlib import Path

import pytest

PROBLEMS = sorted((Path(__file__).resolve().parents[1] / "problems").glob("*/problem.toml"))
FIELDS = {"id": str, "title": str, "kind": str, "time_limit_minutes": int, "stages": int, "summary": str}
BUILD_FIELDS = {"package": str}  # a problem with a starter/ the candidate fills in
CODEBASE_FIELDS = {"test_command": str}  # an existing codebase, run with its own tests


def test_repo_has_problems():
    assert PROBLEMS, "no problems/*/problem.toml found"


@pytest.mark.parametrize("toml_path", PROBLEMS, ids=[p.parent.name for p in PROBLEMS])
def test_problem_metadata(toml_path):
    meta = tomllib.loads(toml_path.read_text())
    build = (toml_path.parent / "starter").is_dir()
    for field, kind in {**FIELDS, **(BUILD_FIELDS if build else CODEBASE_FIELDS)}.items():
        assert isinstance(meta.get(field), kind), f"{field!r} missing or not {kind.__name__}"
    assert toml_path.parent.name.startswith(meta["id"] + "-"), "folder must start with the id"
    assert meta["kind"] in {"build", "debug", "extend"}
    assert meta["time_limit_minutes"] > 0 and meta["stages"] >= 1
    if not build:
        assert (toml_path.parent / "TASKS.md").is_file(), "a codebase problem needs a TASKS.md"
        assert meta["test_command"].strip(), "a codebase problem needs its own test command"
        return
    assert meta["package"].isidentifier(), "package must be an importable name"
    prompt = (toml_path.parent / "PROMPT.md").read_text()
    for stage in range(1, meta["stages"] + 1):
        assert f"## Stage {stage}:" in prompt, f"PROMPT.md has no '## Stage {stage}:' section"
