"""The environments of `deploy/environments.json`, and the files that describe the application."""

from __future__ import annotations

import json
from string import Template

from image import NAME, Refused
from machine import ROOT

DEPLOY = ROOT / "deploy"
Settings = dict[str, object]


def named(name: str) -> tuple[str, Settings]:
    """Find an environment.

    Args:
        name: Its name.

    Returns:
        Where it is, `laptop` or `openshift`, and its settings.

    Raises:
        Refused: There is none with this name.
    """
    every: dict[str, dict[str, Settings]] = json.loads(
        (DEPLOY / "environments.json").read_text("utf-8")
    )
    for place, inside in every.items():
        if name in inside:
            settings = inside[name]
            like = settings.get("like")
            if like:  # the same size as another one, to meet its limits here first
                settings = named(str(like))[1] | settings
            return place, settings
    known = ", ".join(name for inside in every.values() for name in inside)
    raise Refused(f"there is no environment '{name}'; deploy/environments.json has {known}")


def names(place: str) -> list[str]:
    """List the environments of a place.

    Args:
        place: `laptop` or `openshift`.

    Returns:
        Their names.
    """
    every = json.loads((DEPLOY / "environments.json").read_text("utf-8"))
    return list(every.get(place, {}))


def version_of(image: str) -> str:
    """Read the version in an image's name.

    Args:
        image: Its full name.

    Returns:
        What follows the last colon.

    Raises:
        Refused: The name has no version.
    """
    version = image.rsplit("/", 1)[-1].partition(":")[2]
    if not version or version == "latest":
        raise Refused(f"{image} names no version, such as registry.example.com/team/{NAME}:1a2b3c")
    return version


def render(file: str, settings: Settings, image: str, name: str = NAME, run_as: str = "") -> str:
    """Fill in one of the files of `deploy/`.

    Args:
        file: Its name.
        settings: The environment's settings.
        image: The image to run.
        name: What to call the application there.
        run_as: Lines that fix the user number; none where the platform chooses it.

    Returns:
        The file, ready to be applied.
    """
    host = str(settings.get("host") or "")
    values = {
        "NAME": name,
        "IMAGE": image,
        "VERSION": version_of(image),
        "COPIES": str(settings.get("copies", 1)),
        "CPU": str(settings.get("cpu", "100m")),
        "MEMORY": str(settings.get("memory", "512Mi")),
        "HOST": f"\n  host: {host}" if host else "",
        "RUN_AS": run_as,
    }
    return Template((DEPLOY / file).read_text("utf-8")).substitute(values)
