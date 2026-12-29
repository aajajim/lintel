"""What rigor/regulated asks of each release: a component list and a signed record."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "profiles/rigor/regulated/tools/build_records.py"
LOG = "# Release log\n\n| Version | Released | Result |\n|---|---|---|\n"


@unittest.skipIf(shutil.which("ssh-keygen") is None and not os.environ.get("CI"), "needs ssh-keygen")
class BuildRecordsTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.keys = Path(folder.name)
        self.project = self.keys / "project"
        (self.project / "docs/compliance/builds").mkdir(parents=True)
        for name in ("builder", "stranger"):
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", name, "-f", str(self.keys / name)], check=True)
        self.builders = self.project / "docs/compliance/builders"
        self.builders.write_text(f'build namespaces="build-record" {(self.keys / "builder.pub").read_text()}')
        self.git("init", "-q", "-b", "main")
        self.commit = self.save("first")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@example.com", *args], cwd=self.project,
                              check=True, capture_output=True, text=True).stdout.strip()

    def save(self, message: str) -> str:
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def release(self, *versions: str) -> None:
        (self.project / "docs/release-log.md").write_text(LOG + "".join(f"| `{v}` | 2026-12-29 | ok |\n" for v in versions))

    def record(self, version: str, key: str = "builder", commit: str = "") -> Path:
        folder = self.project / "docs/compliance/builds" / version
        folder.mkdir()
        (folder / "components.json").write_text('{"components": []}\n')
        listed = hashlib.sha256((folder / "components.json").read_bytes()).hexdigest()
        (folder / "record.json").write_text(json.dumps({
            "subject": [{"name": "image.tar.gz", "digest": {"sha256": "0" * 64}}, {"name": "components.json", "digest": {"sha256": listed}}],
            "predicate": {"buildDefinition": {"resolvedDependencies": [{"digest": {"gitCommit": commit or self.commit}}]}}}))
        subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", str(self.keys / key), "-n", "build-record", str(folder / "record.json")],
                       check=True, capture_output=True)
        return folder

    def check(self, *args: str) -> tuple[int, str]:
        done = subprocess.run([sys.executable, "-I", str(TOOL), str(self.project), *args], capture_output=True, text=True)
        self.assertEqual(done.stderr, "")
        return done.returncode, done.stdout

    def refused(self, reason: str, *args: str) -> None:
        code, out = self.check(*args)
        self.assertEqual(code, 1, out)
        self.assertIn(reason, out)

    def test_each_release_with_a_signed_record_passes(self) -> None:
        self.assertEqual(self.check()[0], 0, "nothing released yet")
        self.release("1.0.0", "1.1.0")
        self.record("1.0.0")
        self.record("1.1.0")
        self.git("tag", "v1.0.0")
        self.assertEqual(self.check(), (0, "2 release(s), each with a component list and a signed record.\n"))

    def test_a_release_without_them_fails(self) -> None:
        self.release("1.0.0")
        self.refused("components.json, record.json, record.json.sig missing in docs/compliance/builds/1.0.0")
        (self.record("1.0.0") / "components.json").unlink()
        self.refused("1.0.0: components.json missing")

    def test_a_project_that_names_no_builder_fails(self) -> None:
        self.builders.write_text("# to do\n")
        self.refused("names no key")
        self.builders.unlink()
        self.refused("names no key")

    def test_a_stranger_and_a_change_after_signing_are_found(self) -> None:
        self.release("1.0.0", "1.1.0", "1.2.0")
        self.record("1.0.0", key="stranger")
        with (self.record("1.1.0") / "record.json").open("a") as file:
            file.write(" ")
        (self.record("1.2.0") / "components.json").write_text("{}")
        self.refused("1.0.0: the record is not signed")
        self.refused("1.1.0: the record is not signed")
        self.refused("1.2.0: components.json is not the list")

    def test_the_commit_must_be_the_one_released(self) -> None:
        self.release("1.0.0", "1.1.0")
        self.record("1.0.0", commit="1" * 40)
        self.record("1.1.0")
        self.save("second")
        self.git("tag", "v1.1.0")
        self.refused("1.0.0: its commit 111111111111 is not in this repository")
        self.refused("1.1.0: it was built from")

    def test_a_version_cannot_lead_out_of_the_folder(self) -> None:
        self.release("../../etc")
        self.refused("not a version that can name a folder")

    def test_releases_before_the_profile_are_left_out(self) -> None:
        self.release("0.9.0", "1.0.0")
        self.record("1.0.0")
        self.assertEqual(self.check("--since", "1.0.0")[0], 0)
        self.refused("0.9.0: ")
        self.refused("--since: 3.0.0", "--since", "3.0.0")


if __name__ == "__main__":
    unittest.main()
