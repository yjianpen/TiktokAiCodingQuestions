"""Every problem folder must have a valid problem.toml and a PROMPT.md covering each stage."""

import tomllib
from pathlib import Path

import pytest

PROBLEMS = sorted((Path(__file__).resolve().parents[1] / "problems").glob("*/problem.toml"))
FIELDS = {"id": str, "title": str, "kind": str, "time_limit_minutes": int,
          "stages": int, "package": str, "summary": str}


def test_repo_has_problems():
    assert PROBLEMS, "no problems/*/problem.toml found"


@pytest.mark.parametrize("toml_path", PROBLEMS, ids=[p.parent.name for p in PROBLEMS])
def test_problem_metadata(toml_path):
    meta = tomllib.loads(toml_path.read_text())
    for field, kind in FIELDS.items():
        assert isinstance(meta.get(field), kind), f"{field!r} missing or not {kind.__name__}"
    assert toml_path.parent.name.startswith(meta["id"] + "-"), "folder must start with the id"
    assert meta["kind"] in {"build", "debug", "extend"}
    assert meta["time_limit_minutes"] > 0 and meta["stages"] >= 1
    assert meta["package"].isidentifier(), "package must be an importable name"
    prompt = (toml_path.parent / "PROMPT.md").read_text()
    for stage in range(1, meta["stages"] + 1):
        assert f"## Stage {stage}:" in prompt, f"PROMPT.md has no '## Stage {stage}:' section"
