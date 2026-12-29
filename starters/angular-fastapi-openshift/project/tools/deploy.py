"""Run the application in its environments, on this machine and on OpenShift.

Usage:
    python3 tools/deploy.py status
    python3 tools/deploy.py up <environment> [--image <name>]
    python3 tools/deploy.py rollback <environment>
    python3 tools/deploy.py try <environment>        the tests of the screens, on it
    python3 tools/deploy.py rehearse                 production's next step, on this machine
    python3 tools/deploy.py logs|stop|reset <environment>    on this machine
    python3 tools/deploy.py secrets|package <environment>    on OpenShift

`deploy/environments.json` lists them. On this machine: `dev` runs the files as
they are now; `uat` takes the version that `dev` runs; `preprod` takes the one
that `uat` runs, with production's limits. The image is the same all the way.
`reset` deletes the environment's data. `package` writes the files for another
tool to deploy, in `var/package/`.

Exit codes: 0 done; 1 it failed, with the reason; nothing half-done stays.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

from environments import named, names, version_of
from image import Refused, registry_name, version
from laptop import Laptop
from machine import FRONTEND, npm
from openshift import OpenShift


def find(name: str) -> Laptop | OpenShift:
    """Find an environment by its name.

    Args:
        name: Its name.

    Returns:
        The environment.
    """
    place, settings = named(name)
    return Laptop(name, settings) if place == "laptop" else OpenShift(name, settings)


def show() -> None:
    """Print what runs in each environment."""
    for name in names("laptop"):
        there = find(name)
        assert isinstance(there, Laptop)  # noqa: S101 - says to the type checker what names() listed
        image = there.state.get("image", "")
        runs = there.answers()
        if not image:
            print(f"{name:12}nothing yet")
        elif runs:
            print(f"{name:12}{runs}  {there.address}  code: {there.state['code']}")
        else:
            print(f"{name:12}{version_of(image)}, stopped: python3 tools/deploy.py up {name}")
    for name in names("openshift"):
        there = find(name)
        assert isinstance(there, OpenShift)  # noqa: S101 - as above
        image = there.running()
        print(f"{name:12}{version_of(image) if image else 'not set up, or no answer'}")


def try_out(there: Laptop) -> None:
    """Run the tests of the screens on an environment.

    Args:
        there: The environment.

    Raises:
        Refused: It does not run, or a test failed.
    """
    if not there.answers():
        raise Refused(f"{there.name} does not run: python3 tools/deploy.py up {there.name}")
    given = {"APP_ADDRESS": there.address, "ACCESS_CODE": there.state["code"]}
    command = [npm(), "run", "--silent", "e2e"]
    if subprocess.run(command, cwd=FRONTEND, env=os.environ | given, check=False).returncode != 0:
        raise Refused(f"the tests of the screens failed on {there.name}")


def rehearse() -> None:
    """Put UAT's version in pre-production, go back, and forward again, with data in place.

    Raises:
        Refused: A step failed.
    """
    there = find("preprod")
    assert isinstance(there, Laptop)  # noqa: S101 - says to the type checker where it is
    there.up("")
    name = f"rehearsal {time.time_ns()}"
    there.request("POST", "/items", {"name": name})
    print(f"{there.answers()} is in service, with the limits of production.")
    if not there.state.get("previous"):
        print("It is the first version here, so there is no way back to try yet.")
        return
    for step in ("back", "forward"):
        there.rollback()
        if name not in there.request("GET", "/items"):
            raise Refused(f"after going {step}, what was written before is missing")
        print(f"Went {step} to {there.answers()}; what was written before is there.")


def act(do: str, name: str, image: str) -> None:
    """Do one thing to one environment.

    Args:
        do: What to do.
        name: The environment.
        image: The image asked for, or nothing.

    Raises:
        Refused: It cannot be done there, or it failed.
    """
    there = find(name)
    if isinstance(there, Laptop) and do in ("up", "rollback", "try", "logs", "stop", "reset"):
        if do == "up":
            there.up(image)
        elif do == "try":
            try_out(there)
        else:
            {
                "rollback": there.rollback,
                "logs": there.logs,
                "stop": there.stop,
                "reset": there.reset,
            }[do]()
        if do in ("up", "rollback"):
            print(f"{name} runs {there.answers()}: {there.address}")
            print(f"Access code: {there.state['code']}")
    elif isinstance(there, OpenShift) and do in ("up", "rollback", "secrets", "package"):
        if do == "secrets":
            there.secrets()
        elif do == "rollback":
            there.rollback()
            print(f"{name} runs {there.running()}")
        else:
            image = image or registry_name(version())
            if do == "up":
                there.up(image)
                print(f"{name} runs {image}")
            else:
                print(there.package(image))
    else:
        raise Refused(f"{do} is not for {name}; run this with --help")


def main() -> int:
    """Run the command line.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Run the application in its environments.")
    commands = parser.add_subparsers(dest="do", required=True)
    commands.add_parser("status", help="what runs where")
    commands.add_parser("rehearse", help="production's next step, on this machine")
    for do, text in {
        "up": "put a version in service",
        "rollback": "put the version before back",
        "try": "run the tests of the screens on it",
        "logs": "print what the application wrote",
        "stop": "stop it; its data stays",
        "reset": "remove it with its data",
        "secrets": "give it the addresses of its database",  # pragma: allowlist secret
        "package": "write its files for another tool to deploy",
    }.items():
        command = commands.add_parser(do, help=text)
        command.add_argument("environment")
        if do in ("up", "package"):
            command.add_argument("--image", default="", help="the image, by its full name")
    args = parser.parse_args()
    try:
        if args.do == "status":
            show()
        elif args.do == "rehearse":
            rehearse()
        else:
            act(args.do, args.environment, getattr(args, "image", ""))
    except Refused as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
