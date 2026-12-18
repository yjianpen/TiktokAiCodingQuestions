"""Problem 01's starter must import cleanly and leave evaluate for the candidate to write.

It runs in a separate Python process so the starter's `policy_engine` never mixes
with the solution's copy that other tests import.
"""

import subprocess
import sys
from pathlib import Path

STARTER = Path(__file__).resolve().parents[1] / "problems" / "01-agent-security-policy-rule-engine" / "starter"
SCRIPT = """
from policy_engine import PolicyEngine, ToolCall
engine = PolicyEngine({"default": "deny", "rules": []})
try:
    engine.evaluate(ToolCall("shell", {"command": "ls"}))
except NotImplementedError:
    print("stub ok")
"""


def test_problem01_starter_is_a_stub():
    result = subprocess.run([sys.executable, "-c", SCRIPT], cwd=STARTER, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "stub ok"
