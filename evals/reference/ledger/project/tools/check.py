"""The project's check command: tests, then the framework's own checks."""

import subprocess
import sys

STEPS = [
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
    [sys.executable, ".lintel/tools/check.py"],
    [sys.executable, ".lintel/tools/docs_check.py"],
    [sys.executable, ".lintel/tools/spec_check.py"],
    [sys.executable, ".lintel/tools/test_guard.py"],
]

for step in STEPS:
    if subprocess.run(step).returncode != 0:
        print("check failed at: " + " ".join(step[1:]), file=sys.stderr)
        raise SystemExit(1)
print("check passed")
