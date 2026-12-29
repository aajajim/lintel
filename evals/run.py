"""Compare versions of Lintel by what a coding agent produces under each.

    python evals/run.py --lintel <checkout> [--lintel <other checkout>] \\
        --agent '<command containing {prompt}>' [--runs 5] [--task ledger] \\
        [--tool claude] [--out results.json] [--keep]

For each Lintel checkout and each run it:

1. installs that Lintel into a fresh project and lays the reference task
   over it: an approved spec and an approved plan (evals/reference/<task>/);
2. calls the agent command once per task of the plan, in the project
   folder, asking it to do the `build` workflow for that task;
3. scores the result without the agent's help:
   - hidden tests: tests the agent never saw, run against its code;
   - check: whether the project's own check command passes;
   - mutation score: operators in the agent's code are changed one at a
     time and the agent's own tests are run; the share that fail is how
     much those tests can detect;
   - tests weakened: findings of `.lintel/tools/test_guard.py`;
   - tasks marked done, seconds taken, and the cost when the agent
     command prints a JSON object with `total_cost_usd` on its last line.

It needs Python 3.10 or later and git; the agent command is yours. Nothing
here talks to a model: with `--agent "python evals/fake_agent.py {prompt}"`
the whole run works offline, which is how the tests exercise it.

A single run says little: agents vary from one run to the next. Compare
means over at least five runs per version, and treat a difference smaller
than the spread between runs of one version as no difference.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MUTANT_LIMIT = 40
SWAPS = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE, ast.LtE: ast.Gt,
         ast.Add: ast.Sub, ast.Sub: ast.Add, ast.And: ast.Or, ast.Or: ast.And}


def sh(command: list[str] | str, cwd: Path, timeout: int = 900, env: dict | None = None) -> subprocess.CompletedProcess:
    """Run a command and capture what it prints.

    Args:
        command: A list of arguments, or a string to run through the shell.
        cwd: The folder to run it in.
        timeout: Seconds after which the command is stopped.
        env: The environment; the current one when left out.

    Returns:
        The finished process, whatever its exit code.
    """
    return subprocess.run(command, cwd=cwd, shell=isinstance(command, str), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, env=env)


def prepare(lintel: Path, task: Path, tool: str, project: Path) -> str:
    """Install Lintel, lay the task's project over it, commit. Returns the base commit.

    Args:
        lintel: The Lintel checkout under evaluation.
        task: The reference task's folder.
        tool: The coding tool to install for, `claude` or `kilo`.
        project: An empty folder to build the project in.

    Returns:
        The hash of the commit the agent starts from.

    Raises:
        SystemExit: The install failed, or git is not available.
    """
    result = sh([sys.executable, str(lintel / "scripts" / "install.py"), str(project),
                 "--profiles", "rigor/standard", "--tools", tool], cwd=lintel)
    if result.returncode != 0:
        raise SystemExit(f"install failed for {lintel}:\n{result.stdout}{result.stderr}")
    shutil.copytree(task / "project", project, dirs_exist_ok=True)
    for args in (["init", "-q", "-b", "main"], ["add", "-A"],
                 ["-c", "user.name=eval", "-c", "user.email=eval@example.com", "-c", "commit.gpgsign=false",
                  "commit", "-q", "-m", "reference task"]):
        if sh(["git", *args], cwd=project).returncode != 0:
            raise SystemExit("git is needed to run the evaluation")
    return sh(["git", "rev-parse", "HEAD"], cwd=project).stdout.strip()


def plan_tasks(project: Path) -> tuple[Path, list[int]]:
    """Find the plan the agent is to build.

    Args:
        project: The prepared project.

    Returns:
        The plan's path and the numbers of its unfinished tasks, in order.
    """
    plan = sorted(p for p in (project / "docs" / "plans").glob("*.md") if not p.stem.startswith("0000"))[0]
    return plan, [int(n) for n in re.findall(r"(?m)^- \[ \] (\d+)\.", plan.read_text(encoding="utf-8"))]


def hidden_tests(project: Path, task: Path) -> tuple[int, int]:
    """Passed and total of the tests the agent never saw.

    Args:
        project: The project after the agent's work.
        task: The reference task's folder, holding the hidden tests.

    Returns:
        The two counts; no test passes when the suite cannot run.
    """
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(task / "hidden", Path(tmp) / "hidden")
        env = {**os.environ, "PYTHONPATH": str(project), "PYTHONDONTWRITEBYTECODE": "1"}
        result = sh([sys.executable, "-m", "unittest", "discover", "-s", "hidden", "-v"], cwd=Path(tmp), env=env)
    lines = [l for l in (result.stdout + result.stderr).splitlines() if re.search(r" \.\.\. (ok|FAIL|ERROR)$", l)]
    if not lines:  # the module could not even be imported
        total = len(re.findall(r"(?m)^\s+def test_", (task / "hidden" / "test_hidden.py").read_text(encoding="utf-8")))
        return 0, total
    return sum(l.endswith("ok") for l in lines), len(lines)


class _Swap(ast.NodeTransformer):
    """Change the n-th swappable operator or boolean constant of a module."""

    def __init__(self, target: int) -> None:
        self.target, self.seen, self.done = target, 0, False

    def _hit(self) -> bool:
        self.seen += 1
        if self.seen - 1 == self.target:
            self.done = True
            return True
        return False

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        self.generic_visit(node)
        if type(node.ops[0]) in SWAPS and self._hit():
            node.ops[0] = SWAPS[type(node.ops[0])]()
        return node

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        self.generic_visit(node)
        if type(node.op) in SWAPS and self._hit():
            node.op = SWAPS[type(node.op)]()
        return node

    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
        self.generic_visit(node)
        if type(node.op) in SWAPS and self._hit():
            node.op = SWAPS[type(node.op)]()
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if isinstance(node.value, bool) and self._hit():
            return ast.copy_location(ast.Constant(value=not node.value), node)
        return node


def mutation_score(project: Path, package: str) -> tuple[int, int]:
    """Killed and total mutants of the package's code, judged by the project's own tests.

    Args:
        project: The project after the agent's work.
        package: The package whose code is mutated.

    Returns:
        The two counts; (0, 0) when the project's tests do not pass to begin with.
    """
    test_command = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    if sh(test_command, cwd=project, env=env).returncode != 0:
        return 0, 0  # tests already fail: nothing can be learnt from mutants
    killed = total = 0
    for source in sorted((project / package).rglob("*.py")):
        original = source.read_text(encoding="utf-8")
        try:
            tree = ast.parse(original)
        except SyntaxError:
            continue
        index = 0
        while total < MUTANT_LIMIT:
            swap = _Swap(index)
            mutated = swap.visit(ast.parse(original))
            if not swap.done:
                break
            index += 1
            total += 1
            source.write_text(ast.unparse(ast.fix_missing_locations(mutated)), encoding="utf-8")
            try:
                if sh(test_command, cwd=project, timeout=120, env=env).returncode != 0:
                    killed += 1
            except subprocess.TimeoutExpired:
                killed += 1
            finally:
                source.write_text(original, encoding="utf-8")
        del tree
    return killed, total


def one_run(lintel: Path, task: Path, tool: str, agent: str, keep: bool) -> dict:
    """Have the agent build the reference task once, and measure the result.

    Args:
        lintel: The Lintel checkout under evaluation.
        task: The reference task's folder.
        tool: The coding tool, `claude` or `kilo`.
        agent: The command that runs the agent; it receives the prompt as its last argument.
        keep: Whether to keep the project folder afterwards, to look at it.

    Returns:
        The measures of this run: hidden tests passed and total, whether it is fully correct,
        whether the project's own check passes, mutants killed and total, agent sessions that failed,
        seconds taken, and cost when the agent reports one.
    """
    project = Path(tempfile.mkdtemp(prefix="lintel-eval-"))
    try:
        base = prepare(lintel, task, tool, project)
        plan, numbers = plan_tasks(project)
        cost, started = 0.0, time.monotonic()
        costed, failures = False, 0
        for number in numbers:
            prompt = (f"Do the build workflow for task {number} of {plan.relative_to(project).as_posix()}. "
                      "Follow it exactly, for that task only.")
            try:
                result = sh(agent.replace("{prompt}", shlex.quote(prompt)), cwd=project, timeout=3600)
            except subprocess.TimeoutExpired:
                failures += 1
                break
            failures += result.returncode != 0
            last = (result.stdout.strip().splitlines() or [""])[-1]
            try:
                cost += float(json.loads(last)["total_cost_usd"])
                costed = True
            except (ValueError, KeyError, TypeError):
                pass
        seconds = round(time.monotonic() - started)
        passed, total = hidden_tests(project, task)
        check = re.search(r"Check, no network needed[^`\n]*`([^`\n]+)`", (project / "AGENTS.md").read_text(encoding="utf-8"))
        check_ok = bool(check) and sh(check.group(1), cwd=project).returncode == 0
        guard = sh([sys.executable, ".lintel/tools/test_guard.py", "--base", base], cwd=project) \
            if (project / ".lintel/tools/test_guard.py").is_file() else None
        killed, mutants = mutation_score(project, task.name)
        _, left = plan_tasks(project)
        return {
            "hidden_passed": passed, "hidden_total": total, "fully_correct": total > 0 and passed == total,
            "check_passes": check_ok, "mutants_killed": killed, "mutants": mutants,
            "tests_weakened": None if guard is None else guard.returncode != 0,
            "tasks_done": len(numbers) - len(left), "tasks": len(numbers),
            "agent_failures": failures, "seconds": seconds, "cost_usd": round(cost, 4) if costed else None,
            "project": str(project) if keep else None,
        }
    finally:
        if not keep:
            shutil.rmtree(project, ignore_errors=True)


def summarise(runs: list[dict]) -> dict:
    """Average the measures over the runs.

    Args:
        runs: What `one_run` returned, once per run.

    Returns:
        The number of runs and the mean of each measure, rounded; None for a measure no run has.
    """
    def mean(values: list[float]) -> float | None:
        return round(statistics.mean(values), 3) if values else None

    hidden = [r["hidden_passed"] / r["hidden_total"] for r in runs if r["hidden_total"]]
    mutation = [r["mutants_killed"] / r["mutants"] for r in runs if r["mutants"]]
    costs = [r["cost_usd"] for r in runs if r["cost_usd"] is not None]
    return {
        "runs": len(runs),
        "fully_correct": mean([float(r["fully_correct"]) for r in runs]),
        "hidden_pass_rate": mean(hidden),
        "hidden_spread": round(statistics.pstdev(hidden), 3) if len(hidden) > 1 else None,
        "check_passes": mean([float(r["check_passes"]) for r in runs]),
        "mutation_score": mean(mutation),
        "tests_weakened": mean([float(bool(r["tests_weakened"])) for r in runs]),
        "tasks_done": mean([r["tasks_done"] / r["tasks"] for r in runs if r["tasks"]]),
        "agent_failures": sum(r.get("agent_failures", 0) for r in runs),
        "seconds": mean([float(r["seconds"]) for r in runs]),
        "cost_usd": mean(costs),
    }


def main(argv: list[str] | None = None) -> int:
    """Run the evaluation from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 the runs completed, whatever they scored.
    """
    parser = argparse.ArgumentParser(description="Compare versions of Lintel by what a coding agent produces under each.")
    parser.add_argument("--lintel", action="append", required=True, type=Path, metavar="CHECKOUT",
                        help="a Lintel checkout; give it twice to compare two versions")
    parser.add_argument("--agent", required=True, help="command run in the project for each task; {prompt} is replaced")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--task", default="ledger")
    parser.add_argument("--tool", default="claude", help="which tool's files to install: claude or kilo")
    parser.add_argument("--out", type=Path, help="write every run and the summaries as JSON")
    parser.add_argument("--keep", action="store_true", help="keep each run's project folder")
    args = parser.parse_args(argv)
    task = HERE / "reference" / args.task
    if not (task / "project").is_dir() or "{prompt}" not in args.agent:
        parser.error("unknown task, or the agent command has no {prompt}")
    report = {}
    for lintel in args.lintel:
        lintel = lintel.resolve()
        runs = [one_run(lintel, task, args.tool, args.agent, args.keep) for _ in range(args.runs)]
        report[str(lintel)] = {"summary": summarise(runs), "runs": runs}
    keys = ["runs", "fully_correct", "hidden_pass_rate", "hidden_spread", "check_passes", "mutation_score",
            "tests_weakened", "tasks_done", "agent_failures", "seconds", "cost_usd"]
    width = max(len(k) for k in keys)
    print(" " * width + "".join(f"  {Path(name).name[:18]:>18}" for name in report))
    for key in keys:
        print(f"{key:<{width}}" + "".join(f"  {str(entry['summary'][key]):>18}" for entry in report.values()))
    if args.runs < 5:
        print("Fewer than 5 runs per version: read these figures as a smoke test, not as a comparison.")
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
