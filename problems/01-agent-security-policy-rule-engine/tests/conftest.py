"""Puts the chosen copy of `policy_engine` first on sys.path for the tests in this folder.

TARGET=starter | workspace | solution picks the copy. With no TARGET, your workspace
copy is used if it exists (made by `python practice.py start 01`), otherwise the solution.
"""

import os
import sys
from pathlib import Path

PROBLEM = Path(__file__).resolve().parents[1]
WORKSPACE = PROBLEM.parents[1] / "workspace" / PROBLEM.name
TARGET = os.environ.get("TARGET") or ("workspace" if WORKSPACE.is_dir() else "solution")
CODE_DIR = WORKSPACE if TARGET == "workspace" else PROBLEM / TARGET

if not CODE_DIR.is_dir():
    raise RuntimeError(f"TARGET={TARGET!r}: {CODE_DIR} does not exist")
sys.path.insert(0, str(CODE_DIR))
