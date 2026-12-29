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


def command(prompt: str, left: float) -> list[str]:
    """Build the command line of one session.

    Args:
        prompt: The instruction for the agent.
        left: The most this session may spend, in US dollars.

    Returns:
        The arguments, wrapped to hide the folders of `EVAL_HIDE` when it is set.
    """
    claude = ["claude", "-p", prompt, "--output-format", "json", "--model", os.environ.get("EVAL_MODEL", "claude-sonnet-5-6"),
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
        The exit code: 0 the session completed, 1 it failed, 2 the budget is spent.
    """
    log, budget = Path(os.environ["EVAL_LOG"]), float(os.environ["EVAL_BUDGET_USD"])
    left = budget - spent(log)
    if left < 0.01:
        print("evaluation budget spent, session not started", file=sys.stderr)
        return 2
    env = {k: v for k, v in os.environ.items() if k not in INHERITED and not k.startswith("EVAL_")}
    env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="commit.gpgsign", GIT_CONFIG_VALUE_0="false")
    # The log is opened before the session: its folder may be hidden from the agent, never from this script.
    with log.open("a", encoding="utf-8") as out:
        done = subprocess.run(command(sys.argv[1], left), env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        last = (done.stdout.strip().splitlines() or [""])[-1]
        try:
            result = json.loads(last)
        except ValueError:
            result = {"is_error": True, "result": (done.stdout + done.stderr)[-2000:]}
        out.write(json.dumps(result) + "\n")
    print(json.dumps(result))
    return 1 if done.returncode or result.get("is_error") else 0


if __name__ == "__main__":
    raise SystemExit(main())
