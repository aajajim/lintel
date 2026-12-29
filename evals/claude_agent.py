"""Run Claude Code as the agent of evals/run.py, isolated and with a spending limit.

    python evals/run.py ... --agent "python $PWD/evals/claude_agent.py {prompt}"

It starts one `claude -p` session in the current folder and prints its JSON
result as the last line, which is where `run.py` reads the cost. It uses the
sign-in Claude Code already has, and never asks for or prints a credential.

- Settings: `EVAL_MODEL` (default `claude-sonnet-5-6`), `EVAL_EFFORT`
  (default `medium`), `EVAL_LOG` (required: a JSON-lines file, one result per
  session) and `EVAL_BUDGET_USD` (required: no session starts once the log
  adds up to this; a running session is stopped at what was left).
- Only the project's own settings are loaded, not the person's skills, hooks
  or connected services, so both versions are compared on equal terms.
- `EVAL_HIDE`: folders, separated by `:`, that the agent sees empty, for the
  hidden tests and other checkouts. Needs Linux and root.

- `EVAL_INCLUDED_ONLY=1`: for a plan whose included usage is all that may be
  spent. No session starts with an API key set, nor after one that Claude
  Code reported as using extra usage, or as having taken either usage window
  past `EVAL_USAGE_LIMIT` (default 0.8 of it).

It exits with an error when a session fails, so that `run.py` can count it
instead of scoring it as poor work.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

INHERITED = ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_REMOTE_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION",
             "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_CODE_SYNC_SKILLS",
             "CLAUDE_CODE_SYNC_PLUGINS", "CLAUDE_CODE_PLUGIN_RULES", "CLAUDE_EFFORT", "CLAUDE_CODE_REMOTE_SDK_URL",
             "CLAUDE_ADDITIONAL_DIRECTORIES")


def spent(log: Path) -> float:
    """Add up what the logged sessions cost.

    Args:
        log: The JSON-lines file; it may not exist yet.

    Returns:
        The total in US dollars, as Claude Code reported it.
    """
    if not log.is_file():
        return 0.0
    return sum(float(json.loads(line).get("total_cost_usd") or 0) for line in log.read_text(encoding="utf-8").splitlines())


def refusal(log: Path) -> str:
    """Say why no session may start on the included usage of a plan.

    Args:
        log: The JSON-lines file; the last session in it reports the usage.

    Returns:
        The reason, or an empty string when a session may start.
    """
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return "an API key is set, and its use is billed"
    lines = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
    if not lines:
        return ""
    usage = json.loads(lines[-1]).get("rate_limit")
    if usage is None:
        return "the last session did not report its usage"
    if usage.get("isUsingOverage"):
        return "the last session used extra usage, which is billed"
    limit = float(os.environ.get("EVAL_USAGE_LIMIT", "0.8"))
    for name, window in (usage.get("unifiedWindows") or {}).items():
        if window.get("utilization", 0) >= limit:
            return f"{window['utilization']:.0%} of the {name} usage window is used"
    return ""


def read_stream(text: str) -> dict:
    """Read what Claude Code printed during a session.

    Args:
        text: One JSON object per line.

    Returns:
        The result object, with the last report on usage under `rate_limit`; an error when there is no result.
    """
    result, usage = {"is_error": True, "result": text[-2000:]}, None
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "rate_limit_event":
            usage = event.get("rate_limit_info")
        elif event.get("type") == "result":
            result = event
    return {**result, "rate_limit": usage}


def command(prompt: str, left: float) -> list[str]:
    """Build the command line of one session.

    Args:
        prompt: The instruction for the agent.
        left: The most this session may spend, in US dollars.

    Returns:
        The arguments, wrapped to hide the folders of `EVAL_HIDE` when it is set.
    """
    claude = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", os.environ.get("EVAL_MODEL", "claude-sonnet-5-6"),
              "--effort", os.environ.get("EVAL_EFFORT", "medium"), "--permission-mode", "bypassPermissions",
              "--setting-sources", "project", "--strict-mcp-config", "--no-chrome", "--no-session-persistence",
              "--disallowedTools", "WebSearch,WebFetch", "--max-budget-usd", f"{left:.2f}"]
    hidden = [folder for folder in os.environ.get("EVAL_HIDE", "").split(":") if folder]
    if not hidden:
        return claude
    mounts = " && ".join(f"mount -t tmpfs none {shlex.quote(folder)}" for folder in hidden)
    return ["unshare", "-m", "sh", "-c", f'{mounts} && exec "$@"', "sh", *claude]


def main() -> int:
    """Run one session for the prompt given as the only argument.

    Returns:
        The exit code: 0 the session completed, 1 it failed, 2 no session may start.
    """
    log, budget = Path(os.environ["EVAL_LOG"]), float(os.environ["EVAL_BUDGET_USD"])
    left = budget - spent(log)
    if left < 0.01:
        print("evaluation budget spent, session not started", file=sys.stderr)
        return 2
    reason = refusal(log) if os.environ.get("EVAL_INCLUDED_ONLY") else ""
    if reason:
        print(f"session not started: {reason}", file=sys.stderr)
        return 2
    env = {k: v for k, v in os.environ.items() if k not in INHERITED and not k.startswith("EVAL_")}
    env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="commit.gpgsign", GIT_CONFIG_VALUE_0="false")
    # The log is opened before the session: its folder may be hidden from the agent, never from this script.
    with log.open("a", encoding="utf-8") as out:
        done = subprocess.run(command(sys.argv[1], left), env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        result = read_stream(done.stdout if done.stdout.strip() else done.stderr)
        out.write(json.dumps(result) + "\n")
    print(json.dumps(result))
    return 1 if done.returncode or result.get("is_error") else 0


if __name__ == "__main__":
    raise SystemExit(main())
