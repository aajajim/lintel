"""Say what an image is made of and how it was built, and sign that.

Usage:
    python3 tools/build_record.py describe <image archive> <version>
    python3 tools/build_record.py sign <image archive> --key <private key file>

`describe` writes two files beside the archive. `components.json` lists every
package in the image, the system's included (CycloneDX, read by Syft).
`record.json` names the version, the commit and the run that built it, with
the sha256 of the archive and of the list (an in-toto statement of SLSA
provenance). `sign` checks that both files still have those sha256, then writes
`record.json.sig` with an SSH key made for this only.

`deploy/release.py` refuses an archive without them. CI describes in the job
that builds, and signs in another, so no code of the build is near the key.

`describe` needs Docker, `sign` needs `ssh-keygen`.

Exit codes: 0 written; 1 a file changed, or a command failed.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LISTER = "anchore/syft:v1.58.0"
NAMESPACE = "build-record"


def digest(path: Path) -> str:
    """Compute the sha256 of a file.

    Args:
        path: The file.

    Returns:
        The sha256, in hexadecimal.
    """
    total = hashlib.sha256()
    with path.open("rb") as file:
        while block := file.read(1 << 20):
            total.update(block)
    return total.hexdigest()


def list_components(archive: Path) -> str:
    """List what an image contains.

    Args:
        archive: The image, as `docker save` wrote it, compressed or not.

    Returns:
        The list, as CycloneDX JSON.
    """
    with tempfile.TemporaryDirectory() as folder:
        plain = Path(folder) / "image.tar"
        with archive.open("rb") as file:
            compressed = file.read(2) == b"\x1f\x8b"
        reader = gzip.open if compressed else open
        with reader(archive, "rb") as source, plain.open("wb") as target:
            shutil.copyfileobj(source, target)
        Path(folder).chmod(0o755)
        command = ["docker", "run", "--rm", "--network", "none", "--volume", f"{folder}:/in:ro"]
        command += ["--env", "SYFT_CHECK_FOR_APP_UPDATE=false", LISTER, "scan", "--quiet"]
        command += ["--select-catalogers=-file", "--output=cyclonedx-json"]
        command += ["docker-archive:/in/image.tar"]
        return subprocess.run(command, check=True, stdout=subprocess.PIPE, text=True).stdout


def describe(archive: Path, version: str) -> None:
    """Write the component list and the unsigned record beside the archive.

    Args:
        archive: The image, as `docker save` wrote it.
        version: The version it was built as.
    """
    components = archive.with_name("components.json")
    components.write_text(list_components(archive), encoding="utf-8")
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], check=True, stdout=subprocess.PIPE, text=True
    ).stdout.strip()
    run = {name: os.environ.get(f"GITHUB_{name}", "") for name in ("SERVER_URL", "REPOSITORY")}
    source = "/".join(run.values()) if all(run.values()) else ""
    number = os.environ.get("GITHUB_RUN_ID", "")
    record = {
        "_type": "https://in-toto.io/Statement/v1",
        "subject": [
            {"name": path.name, "digest": {"sha256": digest(path)}}
            for path in (archive, components)
        ],
        "predicateType": "https://slsa.dev/provenance/v1",
        "predicate": {
            "buildDefinition": {
                "buildType": "https://docs.docker.com/reference/cli/docker/buildx/build",
                "externalParameters": {"version": version, "source": source},
                "resolvedDependencies": [{"uri": source, "digest": {"gitCommit": commit}}],
            },
            "runDetails": {
                "builder": {"id": os.environ.get("GITHUB_WORKFLOW_REF", "a person's machine")},
                "metadata": {
                    "invocationId": f"{source}/actions/runs/{number}" if number else "",
                    "finishedOn": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                },
            },
        },
    }
    text = json.dumps(record, indent=2) + "\n"
    archive.with_name("record.json").write_text(text, encoding="utf-8")


def sign(archive: Path, key: Path) -> None:
    """Sign the record of an archive, once it is seen to describe it.

    Args:
        archive: The image; its record and component list are beside it.
        key: The private key, readable by its owner only.

    Raises:
        SystemExit: A file is not the one the record describes.
    """
    record = archive.with_name("record.json")
    for subject in json.loads(record.read_text(encoding="utf-8"))["subject"]:
        if digest(archive.with_name(subject["name"])) != subject["digest"]["sha256"]:
            raise SystemExit(f"error: {subject['name']} is not the file the record describes")
    record.with_name("record.json.sig").unlink(missing_ok=True)
    command = ["ssh-keygen", "-Y", "sign", "-f", str(key), "-n", NAMESPACE, str(record)]
    subprocess.run(command, check=True)


def main() -> int:
    """Run the command line.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Record how an image was built, and sign it.")
    commands = parser.add_subparsers(dest="command", required=True)
    describing = commands.add_parser("describe", help="write components.json and record.json")
    describing.add_argument("archive", type=Path, help="the image, as docker save wrote it")
    describing.add_argument("version", help="the version it was built as")
    signing = commands.add_parser("sign", help="write record.json.sig")
    signing.add_argument("archive", type=Path, help="the image, as docker save wrote it")
    signing.add_argument("--key", type=Path, required=True, help="the private key")
    args = parser.parse_args()
    try:
        if args.command == "describe":
            describe(args.archive.resolve(), args.version)
        else:
            sign(args.archive.resolve(), args.key)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
