"""Unit tests for the reference solution's internals. They run only when the target is the solution,
so they never import the solution into a session that is testing the starter or your workspace.
"""

import os
import sys
from pathlib import Path

SOLUTION = Path(__file__).resolve().parents[1]
WORKSPACE = SOLUTION.parents[2] / "workspace" / SOLUTION.parent.name
TARGET = os.environ.get("TARGET") or ("workspace" if WORKSPACE.is_dir() else "solution")

if TARGET == "solution":
    sys.path.insert(0, str(SOLUTION))
else:
    collect_ignore_glob = ["test_*.py"]
