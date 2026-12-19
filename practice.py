"""Practice CLI for the problems in problems/: list, start, test and grade them.

Run `python practice.py help` for the commands. main() dispatches through COMMANDS, and
each later PR adds one row; find_problem turns what you type ("01", "1" or part of a
name) into a problem folder.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
PROBLEMS = ROOT / "problems"

# Registry of commands: name -> (handler, one-line help). A handler takes the words after
# the command name and returns the exit code. Each command PR adds its row here.
COMMANDS: dict[str, tuple[Callable[[list[str]], int], str]] = {}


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


def list_problems(args: list[str], problems_dir: Path = PROBLEMS) -> int:
    """`practice.py list`: one line per problem with its id, title, kind, time and stages."""
    if args:
        print(f"practice.py list takes no arguments, not {' '.join(args)!r}", file=sys.stderr)
        return 2
    metas = [tomllib.loads(toml.read_text()) for toml in sorted(problems_dir.glob("*/problem.toml"))]
    if not metas:
        print(f"no problems found in {problems_dir}", file=sys.stderr)
        return 1
    width = max(len(meta["title"]) for meta in metas)
    for meta in metas:
        print(f"{meta['id']}  {meta['title']:<{width}}  {meta['kind']:<6} "
              f"{meta['time_limit_minutes']:>3} min  {meta['stages']} stages")
    return 0


COMMANDS["list"] = (list_problems, "list the problems")


def start_problem(args: list[str], root: Path = ROOT) -> int:
    """`practice.py start <problem>`: copy its starter into workspace/ and note the time.

    The copy goes to workspace/<problem folder>/, which the problem's tests then use by
    default. A problem with no starter/ is an existing codebase with planted bugs: the
    whole folder is copied except its solution/ (the reference answers), and you follow
    its TASKS.md. workspace/ is git-ignored, so your work stays out of commits. The start
    time (seconds since the epoch) goes in .started there, for `grade` to time you.
    It never overwrites a workspace that already exists.
    """
    if len(args) != 1:
        print("usage: python practice.py start <problem>   (an id such as 01, or part of a name)",
              file=sys.stderr)
        return 2
    folder, meta = find_problem(args[0], root / "problems")
    workspace = root / "workspace" / folder.name
    if workspace.exists():
        print(f"{workspace} already exists: keep working there, or delete it to start over",
              file=sys.stderr)
        return 1
    starter = folder / "starter"
    source = starter if starter.is_dir() else folder
    shutil.copytree(source, workspace, ignore=shutil.ignore_patterns("__pycache__", "out", "solution"))
    (workspace / ".started").write_text(f"{time.time():.0f}\n")
    guide = folder / "PROMPT.md" if starter.is_dir() else workspace / "TASKS.md"
    run = meta.get("test_command", f"python practice.py test {meta['id']}")
    print(f"Started {meta['id']} ({meta['title']}): {meta['time_limit_minutes']} minutes.\n"
          f"Read {guide.relative_to(root)}, write your code in "
          f"{workspace.relative_to(root)}, then run: {run}")
    return 0


COMMANDS["start"] = (start_problem, "copy a problem's starter into workspace/ and start the clock")


def run_pytest(paths: list[Path], target: str | None, root: Path = ROOT) -> tuple[int, int, str]:
    """Run pytest on `paths` in a fresh process and return (passed, total, its output).

    TARGET is set to `target` (starter, workspace or solution), or removed for None so
    each problem's conftest picks its default. A fresh process means no copy of a
    problem's package is already imported. total counts passed, failed and errored
    tests (errors include files that fail to import); skipped tests don't count.
    """
    env = {key: value for key, value in os.environ.items() if key != "TARGET"}
    if target:
        env["TARGET"] = target
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *map(str, paths)],
        cwd=root, env=env, capture_output=True, text=True,
    )
    output = result.stdout + result.stderr
    summary = output.strip().splitlines()[-1] if output.strip() else ""
    counts = {word.rstrip("s"): int(n) for n, word in re.findall(r"(\d+) (passed|failed|errors?)\b", summary)}
    passed = counts.get("passed", 0)
    return passed, passed + counts.get("failed", 0) + counts.get("error", 0), output


def test_problem(args: list[str], root: Path = ROOT) -> int:
    """`practice.py test <problem> [--stage N]`: run the visible tests on your workspace.

    With --stage N only tests/test_stageN*.py run; without it, every tests/test_*.py does.
    tests/hidden/ never runs here: those are for `grade`. It prints pytest's output, then
    a passed/total line, and exits 0 only when every test that ran passed. A codebase problem
    (one with a test_command, such as "go test ./...") runs that command in your workspace
    instead, all at once, and exits 0 only if it passes.
    """
    stage = args[2] if len(args) == 3 and args[1] == "--stage" else None
    if len(args) not in (1, 3) or (len(args) == 3 and not (stage or "").isdigit()):
        print("usage: python practice.py test <problem> [--stage N]", file=sys.stderr)
        return 2
    folder, meta = find_problem(args[0], root / "problems")
    if stage and not 1 <= int(stage) <= meta["stages"]:
        print(f"{meta['id']} has stages 1 to {meta['stages']}, not {stage}", file=sys.stderr)
        return 2
    workspace = root / "workspace" / folder.name
    if not workspace.is_dir():
        print(f"no workspace for {meta['id']} yet: run python practice.py start {meta['id']}",
              file=sys.stderr)
        return 1
    if "test_command" in meta:  # an existing codebase, tested by its own command
        if stage:
            print(f"{meta['id']} runs its own tests all at once: leave out --stage", file=sys.stderr)
            return 2
        try:
            code = subprocess.run(shlex.split(meta["test_command"]), cwd=workspace).returncode
        except FileNotFoundError as error:  # the language toolchain isn't installed
            print(f"cannot run {meta['test_command']!r}: {error}", file=sys.stderr)
            return 1
        print(f"{meta['id']} {meta['test_command']}: {'passed' if code == 0 else f'failed (exit {code})'}")
        return 0 if code == 0 else 1
    paths = sorted((folder / "tests").glob(f"test_stage{stage}*.py" if stage else "test_*.py"))
    passed, total, output = run_pytest(paths, "workspace", root)
    print(output, end="")
    print(f"{meta['id']} {'stage ' + stage if stage else 'all stages'}: {passed}/{total} passed")
    return 0 if total and passed == total else 1


COMMANDS["test"] = (test_problem, "run a problem's visible tests on your workspace")


def grade_problem(args: list[str], root: Path = ROOT) -> int:
    """`practice.py grade <problem>`: run the visible and hidden tests and time the attempt.

    It prints passed/total for the visible tests and for tests/hidden/, and the minutes
    since `start` (from .started) against the problem's time limit. Only the counts are
    shown, not pytest's output: run `test` to see failures. The result is PASS, and the
    exit 0, only when both sets have tests and all of them pass, within the time limit.
    A codebase problem (one with a test_command) has no hidden tests: its own command must
    pass within the time limit, and you check each task in its TASKS.md yourself.
    """
    if len(args) != 1:
        print("usage: python practice.py grade <problem>", file=sys.stderr)
        return 2
    folder, meta = find_problem(args[0], root / "problems")
    workspace = root / "workspace" / folder.name
    if not workspace.is_dir():
        print(f"no workspace for {meta['id']} yet: run python practice.py start {meta['id']}",
              file=sys.stderr)
        return 1
    if "test_command" in meta:  # an existing codebase: its own tests, and no hidden ones
        try:
            code = subprocess.run(shlex.split(meta["test_command"]), cwd=workspace, capture_output=True).returncode
        except FileNotFoundError as error:  # the language toolchain isn't installed
            print(f"cannot run {meta['test_command']!r}: {error}", file=sys.stderr)
            return 1
        tests_pass = code == 0
        lines = [f"  own tests:     {meta['test_command']}: {'passed' if tests_pass else f'failed (exit {code})'}",
                 "  hidden tests:  none: check each task in TASKS.md yourself"]
    else:
        visible = run_pytest(sorted((folder / "tests").glob("test_*.py")), "workspace", root)
        hidden = run_pytest(sorted((folder / "tests" / "hidden").glob("test_*.py")), "workspace", root)
        tests_pass = all(total and done == total for done, total, _ in (visible, hidden))
        lines = [f"  visible tests: {visible[0]}/{visible[1]}", f"  hidden tests:  {hidden[0]}/{hidden[1]}"]
    started = (workspace / ".started").read_text().strip() if (workspace / ".started").exists() else ""
    minutes = int(time.time() - int(started)) // 60 if started.isdigit() else None
    limit = meta["time_limit_minutes"]
    on_time = minutes is not None and minutes <= limit
    passed = tests_pass and on_time
    clock = "unknown (no start time in .started)" if minutes is None else f"{minutes} of {limit} minutes"
    print("\n".join([f"Grade for {meta['id']} ({meta['title']})", *lines,
                     f"  time:          {clock}{'' if on_time or minutes is None else ', over the limit'}",
                     f"Result: {'PASS' if passed else 'FAIL'}"]))
    return 0 if passed else 1


COMMANDS["grade"] = (grade_problem, "run visible and hidden tests on your workspace and time it")


def main(argv: list[str] | None = None) -> int:
    """Run the command named by argv[0] (default: the command line) and return its exit code.

    "help", "-h" and "--help" print the commands and return 0; no command prints them to
    stderr and returns 2, as does an unknown command. A LookupError from a command (such
    as find_problem's "no problem matches") is printed as a message, not a traceback.
    """
    args = sys.argv[1:] if argv is None else argv
    name = args[0] if args else None
    if name in COMMANDS:
        handler, _ = COMMANDS[name]
        try:
            return handler(args[1:])
        except LookupError as error:
            print(f"practice.py {name}: {error}", file=sys.stderr)
            return 2
    usage = "usage: python practice.py <command> [args]\n\ncommands:\n" + "".join(
        f"  {command:<8} {text}\n" for command, (_, text) in COMMANDS.items()
    )
    if name in ("help", "-h", "--help"):
        print(usage, end="")
        return 0
    print((f"unknown command {name!r}\n\n" if name else "") + usage, end="", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
