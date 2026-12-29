"""Tests for `scripts/release.py`, which guards what a release tag may point at."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = "scripts/release.py"


class ReleaseTests(unittest.TestCase):
    """The script runs in a small checkout, so its result does not depend on Lintel's current version."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.write("scripts/install.py", 'FRAMEWORK_VERSION = "1.2.3"\n')
        self.write("README.md", "Status: version 1.2.3, a sample.\n")
        self.write("CHANGELOG.md", "# Changelog\n\n## 1.2.3 (2026-01-02)\n\nNew things.\n\n- One.\n\n"
                                   "## 1.2.2 (2026-01-01)\n\nOld things.\n")
        self.write(SCRIPT, (ROOT / SCRIPT).read_text(encoding="utf-8"))

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def release(self, *args: str) -> tuple[int, str]:
        result = subprocess.run([sys.executable, str(self.root / SCRIPT), *args], capture_output=True, text=True)
        return result.returncode, result.stdout + result.stderr

    def test_a_matching_tag_passes_and_gets_only_its_own_notes(self) -> None:
        notes = self.root / "notes.md"
        code, out = self.release("--tag", "v1.2.3", "--notes", str(notes))
        self.assertEqual((code, out.strip()), (0, "ready to release as v1.2.3"))
        self.assertEqual(notes.read_text(encoding="utf-8"), "New things.\n\n- One.\n")

    def test_a_tag_for_another_version_is_refused(self) -> None:
        for tag in ("v1.2.2", "1.2.3", "v1.2.3-rc1", ""):
            code, out = self.release("--tag", tag)
            self.assertEqual(code, 1, tag)
            self.assertIn("expected v1.2.3", out)

    def test_a_readme_left_behind_is_refused(self) -> None:
        self.write("README.md", "Status: version 1.2.2, a sample.\n")
        code, out = self.release()
        self.assertEqual(code, 1)
        self.assertIn("README.md", out)

    def test_missing_undated_or_empty_notes_are_refused(self) -> None:
        for text in ("## 1.2.2 (2026-01-01)\n\nOld.\n", "## 1.2.3\n\nNew.\n",
                     "## 1.2.3 (2026-01-02)\n\n## 1.2.2 (2026-01-01)\n\nOld.\n"):
            self.write("CHANGELOG.md", text)
            code, out = self.release()
            self.assertEqual(code, 1, text)
            self.assertIn("CHANGELOG.md", out)


if __name__ == "__main__":
    unittest.main()
