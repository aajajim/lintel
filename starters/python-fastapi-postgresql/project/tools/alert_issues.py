"""Turn the alerts of an environment into GitHub issues, one per alert.

Usage, in GitHub Actions:
    python3 tools/alert_issues.py <environment> <alerts.json>

The file holds what `deploy/release.py alerts` printed. An alert opens an
issue with the label `alert`. While that issue is open, the same alert opens
no other: it is only noted there when it stops and when it starts again. The
issue is closed by whoever has dealt with it, never by this script.

It reads `GITHUB_REPOSITORY`, `GITHUB_TOKEN` and `GITHUB_API_URL`, as set by
GitHub Actions, and needs the permission to write issues. An issue holds the
alert's name, its target, the value read and the version in service: nothing
from the application's logs or data, since a repository may be public.

Exit codes: 0 done; 1 the file cannot be read or GitHub refused.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

LABEL, STOPPED = "alert", "alert-stopped"
# While one of these is raised, that another alert is absent proves nothing.
BLIND = {"MonitorDown", "NoAnswer"}


def github(method: str, path: str, body: dict[str, Any] | None = None) -> Any:  # noqa: ANN401
    """Call the GitHub API on this repository's issues.

    Args:
        method: The HTTP method.
        path: What follows `/issues` in the address.
        body: What to send, if anything.

    Returns:
        GitHub's answer, read from JSON; None when it is empty.
    """
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    request = urllib.request.Request(
        f"{api}/repos/{os.environ['GITHUB_REPOSITORY']}/issues{path}",
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as answer:
        text = answer.read()
    return json.loads(text) if text else None


def open_issues(environment: str) -> dict[str, dict[str, Any]]:
    """List the open issues of an environment's alerts.

    Args:
        environment: The environment's name.

    Returns:
        The issue of each alert, by the alert's name.
    """
    found: dict[str, dict[str, Any]] = {}
    page = 1
    while issues := github("GET", f"?state=open&labels={LABEL}&per_page=100&page={page}"):
        for issue in issues:
            name = rf"<!-- alert: {re.escape(environment)}/(\w+) -->"
            mark = re.search(name, issue["body"] or "")
            if mark and "pull_request" not in issue:
                found.setdefault(mark.group(1), issue)
        page += 1
    return found


def describe(environment: str, alert: dict[str, str], version: str) -> str:
    """Write the text of a new issue.

    Args:
        environment: Where the alert was raised.
        alert: The alert, as `release.py alerts` gives it.
        version: The version in service, or '' when none is healthy.

    Returns:
        The text, with the mark by which the issue is found again.
    """
    key = f"{environment}/{alert['name']}"
    return f"""{alert["summary"]}

| | |
|---|---|
| Alert | `{key}` |
| Service target | {alert["target"] or "none"} |
| Raised at | {alert["since"] or "unknown"} |
| Value read | {alert["value"] or "none"} |
| Version in service | {f"`{version}`" if version else "none is healthy"} |

To deal with it, run the `triage` workflow with this issue. While the issue is
open, the same alert opens no other.

<!-- alert: {key} -->
"""


def report(environment: str, state: dict[str, Any]) -> None:
    """Bring the issues in line with the alerts that are raised.

    Args:
        environment: The environment's name.
        state: What `release.py alerts` printed.
    """
    issues = open_issues(environment)
    raised = {alert["name"]: alert for alert in state["alerts"]}
    for name, alert in raised.items():
        issue = issues.get(name)
        if issue is None:
            title = f"Alert on {environment}: {name}"
            body = describe(environment, alert, state["version"])
            made = github("POST", "", {"title": title, "body": body, "labels": [LABEL]})
            print(f"{name}: opened issue {made['number']}")
        elif STOPPED in {label["name"] for label in issue["labels"]}:
            number, version = issue["number"], state["version"] or "none healthy"
            text = f"Raised again, at {alert['since'] or 'an unknown time'}. In service: {version}."
            github("POST", f"/{number}/comments", {"body": text})
            github("DELETE", f"/{number}/labels/{STOPPED}")
            print(f"{name}: raised again, noted in issue {number}")
        else:
            print(f"{name}: already in issue {issue['number']}")
    if BLIND & set(raised):
        return
    for name, issue in issues.items():
        if name not in raised and STOPPED not in {label["name"] for label in issue["labels"]}:
            number = issue["number"]
            text = "The alert has stopped. Its cause may still be there."
            github("POST", f"/{number}/comments", {"body": text})
            github("POST", f"/{number}/labels", {"labels": [STOPPED]})
            print(f"{name}: stopped, noted in issue {number}")


def main() -> int:
    """Run the command line.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Turn alerts into GitHub issues.")
    parser.add_argument("environment", help="the environment's name, such as staging")
    parser.add_argument("alerts", type=Path, help="what release.py alerts printed")
    args = parser.parse_args()
    try:
        state = json.loads(args.alerts.read_text(encoding="utf-8"))
        report(args.environment, state)
    except (OSError, ValueError, KeyError) as error:  # an HTTP error is an OSError
        print(f"error: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
