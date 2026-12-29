"""Projects made with each released version, updated to this one.

Needs the history: a clone made with `--depth` cannot install an old version,
and the test then fails instead of passing without having looked.
"""

from __future__ import annotations

import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from test_install import FULL, install  # noqa: E402

# The commit of `main` that each version was released from. Add one at each release.
RELEASED = {
    "0.11.2": "03f928a",
    "0.12.0": "f8db6ca",
    "0.13.0": "dbda1fe",
    "0.14.0": "ea5a4c2",
    "0.15.0": "1270d51",
    "0.16.0": "26e412c",
    "1.0.0": "a6e80a6", "1.1.0": "de7cb8c", "1.2.0": "4db561d",
    "1.3.0": "256d9e2",
}
SELECTIONS = {"small": "rigor/standard,database/sqlite", "every kind of profile": FULL}


class UpgradeTests(unittest.TestCase):
    """The installer run again over what an older one left."""

    @classmethod
    def setUpClass(cls) -> None:
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name)
        for version, commit in RELEASED.items():
            packed = subprocess.run(["git", "archive", commit], cwd=ROOT, capture_output=True)
            if packed.returncode != 0:
                raise AssertionError(f"version {version} is not in this clone: fetch the whole history")
            with tarfile.open(fileobj=io.BytesIO(packed.stdout)) as archive:
                archive.extractall(cls.base / version, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))

    def command(self, project: Path, *args: str) -> str:
        done = subprocess.run([sys.executable, *args], cwd=project, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, f"{args}\n{done.stdout}{done.stderr}")
        return done.stdout

    def older_project(self, version: str, profiles: str) -> Path:
        """Make a project the way a person did with an older version, with code, documents and settings of its own."""
        project = Path(tempfile.mkdtemp(dir=self.base)) / "bookings"
        project.mkdir()
        self.command(self.base / version, "scripts/install.py", str(project), "--profiles", profiles, "--tools", "claude,kilo")
        self.assertEqual(json.loads((project / ".lintel/manifest.json").read_text())["framework_version"], version)
        shutil.copytree(ROOT / "evals/reference/bookings/project", project, dirs_exist_ok=True)
        settings = project / ".claude/settings.json"
        content = json.loads(settings.read_text())
        content["permissions"]["allow"] = ["Bash(make demo)"]
        settings.write_text(json.dumps(content, indent=2))
        for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["-c", "user.name=a", "-c", "user.email=a@example.com", "commit", "-qm", "x"]):
            subprocess.run(["git", *args], cwd=project, check=True)
        return project

    def test_an_older_project_is_updated_and_its_check_passes(self) -> None:
        for version in RELEASED:
            for name, profiles in SELECTIONS.items():
                with self.subTest(f"from {version}, {name}"):
                    project = self.older_project(version, profiles)
                    managed = set(json.loads((project / ".lintel/manifest.json").read_text())["managed"])
                    listed = subprocess.run(["git", "ls-files"], cwd=project, capture_output=True, text=True, check=True).stdout.split("\n")
                    own = {f: (project / f).read_bytes() for f in listed if f and f not in managed and not f.startswith((".lintel/", ".claude/", ".kilo", "kilo", ".agents/"))}
                    self.assertGreater(len(own), 15)

                    self.command(ROOT, "scripts/install.py", str(project))
                    manifest = json.loads((project / ".lintel/manifest.json").read_text())
                    self.assertEqual(manifest["framework_version"], install.FRAMEWORK_VERSION)
                    self.assertEqual([f for f, text in own.items() if (project / f).read_bytes() != text], [], "files of the project were changed")
                    self.assertIn("Bash(make demo)", (project / ".claude/settings.json").read_text(), "its own settings are kept")
                    self.command(project, "tools/check.py")
                    self.command(project, ".lintel/tools/status.py", "--text")
                    self.command(ROOT, "scripts/install.py", str(project), "--check")

    def test_every_version_in_the_changelog_is_tried(self) -> None:
        changelog = re.findall(r"(?m)^## (\d+\.\d+\.\d+)", (ROOT / "CHANGELOG.md").read_text())
        released = changelog[changelog.index(install.FRAMEWORK_VERSION) + 1:]
        self.assertEqual(set(released[:released.index("0.11.2") + 1]), set(RELEASED))


if __name__ == "__main__":
    unittest.main()
