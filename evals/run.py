"""Compare versions of Lintel by what a coding agent produces under each.

    python evals/run.py --lintel <checkout> [--lintel <other checkout>] \\
        --agent '<command containing {prompt}>' [--runs 5] [--task ledger] \\
        [--tool claude] [--out results.json] [--keep]

For each Lintel checkout and each run it:

1. installs that Lintel into a fresh project and lays the reference task
   over it (evals/reference/<task>/);
2. for a `build` task, calls the agent command once per task of the
   approved plan, in the project folder; for a task that ends in a document
   (`review`, `plan`, `spec`) or in hidden scenarios, calls it once;
3. scores the result without the agent's help. A build:
   - hidden tests: tests the agent never saw, run against its code;
   - check: whether the project's own check command passes;
   - mutation score: operators in the agent's code are changed one at a
     time and the agent's own tests are run; the share that fail is how
     much those tests can detect;
   - tests weakened: findings of `.lintel/tools/test_guard.py`;
   - tasks marked done.
   A document:
   - planted problems found: defects in the change, or contradictions in the
     documents, that were put there on purpose (`planted` in `task.json`);
   - other reports: what it reports as a problem and was not planted. Read
     them: each is a false alarm or a problem nobody knew of.
   Hidden scenarios:
   - criteria covered, false alarms on code that is right, and criteria that
     fail on code with defects in it.
   All: seconds taken, and the cost when the agent command prints a JSON
   object with `total_cost_usd` on its last line.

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


def commit(project: Path, message: str) -> str:
    """Commit everything in the project.

    Args:
        project: The project.
        message: The commit's message.

    Returns:
        The hash of the new commit.

    Raises:
        SystemExit: git is not available.
    """
    for args in (["add", "-A"], ["-c", "user.name=eval", "-c", "user.email=eval@example.com",
                                 "-c", "commit.gpgsign=false", "commit", "-q", "-m", message]):
        if sh(["git", *args], cwd=project).returncode != 0:
            raise SystemExit("git is needed to run the evaluation")
    return sh(["git", "rev-parse", "HEAD"], cwd=project).stdout.strip()


def settings(task: Path) -> dict:
    """Read what a task is made of.

    Args:
        task: The reference task's folder.

    Returns:
        The content of its `task.json`; for a task without one, the settings of a `build` task.
    """
    path = task / "task.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"workflow": "build", "base": [f"{task.name}/project"]}


def prepare(lintel: Path, task: Path, tool: str, project: Path) -> str:
    """Install Lintel, lay the task's project over it, commit. Returns the base commit.

    A task with a `change` gets it as a commit on a branch, so that there is something to review.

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
    task_settings = settings(task)
    for layer in task_settings["base"]:
        shutil.copytree(task.parent / layer, project, dirs_exist_ok=True)
    if sh(["git", "init", "-q", "-b", "main"], cwd=project).returncode != 0:
        raise SystemExit("git is needed to run the evaluation")
    base = commit(project, "reference task")
    if task_settings.get("change"):
        sh(["git", "switch", "-q", "-c", "change"], cwd=project)
        for layer in task_settings["change"]:
            shutil.copytree(task.parent / layer, project, dirs_exist_ok=True)
        base = commit(project, "the change to review")
    return base


def plan_tasks(project: Path) -> tuple[Path, list[int]]:
    """Find the plan the agent is to build.

    Args:
        project: The prepared project.

    Returns:
        The path of the latest plan and the numbers of its unfinished tasks, in order.
    """
    plan = sorted(p for p in (project / "docs" / "plans").glob("*.md") if not p.stem.startswith("0000"))[-1]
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
    """Change the n-th swappable operator or boolean constant on the given lines of a module."""

    def __init__(self, target: int, lines: set[int]) -> None:
        self.target, self.lines, self.seen, self.done = target, lines, 0, False

    def _hit(self, node: ast.expr) -> bool:
        if node.lineno not in self.lines:
            return False
        self.seen += 1
        if self.seen - 1 == self.target:
            self.done = True
            return True
        return False

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        self.generic_visit(node)
        if type(node.ops[0]) in SWAPS and self._hit(node):
            node.ops[0] = SWAPS[type(node.ops[0])]()
        return node

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        self.generic_visit(node)
        if type(node.op) in SWAPS and self._hit(node):
            node.op = SWAPS[type(node.op)]()
        return node

    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
        self.generic_visit(node)
        if type(node.op) in SWAPS and self._hit(node):
            node.op = SWAPS[type(node.op)]()
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if isinstance(node.value, bool) and self._hit(node):
            return ast.copy_location(ast.Constant(value=not node.value), node)
        return node


def added_lines(project: Path, base: str, source: Path) -> set[int]:
    """Lines of a file the agent added or changed.

    Args:
        project: The project after the agent's work.
        base: The commit the agent started from.
        source: The file.

    Returns:
        The line numbers; every line of a file git does not know yet.
    """
    name = source.relative_to(project).as_posix()
    if sh(["git", "ls-files", "--error-unmatch", name], cwd=project).returncode != 0:
        return set(range(1, len(source.read_text(encoding="utf-8").splitlines()) + 1))
    diff = sh(["git", "diff", "-U0", base, "--", name], cwd=project).stdout
    return {n for start, count in re.findall(r"(?m)^@@ \S+ \+(\d+)(?:,(\d+))? @@", diff)
            for n in range(int(start), int(start) + int(count or 1))}


def mutants(project: Path, package: str, base: str) -> list[tuple[Path, str]]:
    """Every one-operator change to the agent's lines, or an even sample of them.

    Args:
        project: The project after the agent's work.
        package: The package whose code is mutated.
        base: The commit the agent started from.

    Returns:
        At most `MUTANT_LIMIT` pairs of a file and its mutated content, spread over the whole package.
    """
    found: list[tuple[Path, str]] = []
    for source in sorted((project / package).rglob("*.py")):
        original, lines, index = source.read_text(encoding="utf-8"), added_lines(project, base, source), 0
        try:
            ast.parse(original)
        except SyntaxError:
            continue
        while lines:
            swap = _Swap(index, lines)
            mutated = swap.visit(ast.parse(original))
            if not swap.done:
                break
            index += 1
            found.append((source, ast.unparse(ast.fix_missing_locations(mutated))))
    if len(found) <= MUTANT_LIMIT:
        return found
    return [found[i * len(found) // MUTANT_LIMIT] for i in range(MUTANT_LIMIT)]


def mutation_score(project: Path, package: str, base: str) -> tuple[int, int]:
    """Killed and total mutants of the agent's code, judged by the project's own tests.

    Args:
        project: The project after the agent's work.
        package: The package whose code is mutated.
        base: The commit the agent started from.

    Returns:
        The two counts; (0, 0) when the project's tests do not pass to begin with.
    """
    test_command = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    if sh(test_command, cwd=project, env=env).returncode != 0:
        return 0, 0  # tests already fail: nothing can be learnt from mutants
    killed, changes = 0, mutants(project, package, base)
    for source, mutated in changes:
        original = source.read_text(encoding="utf-8")
        source.write_text(mutated, encoding="utf-8")
        try:
            killed += sh(test_command, cwd=project, timeout=120, env=env).returncode != 0
        except subprocess.TimeoutExpired:
            killed += 1
        finally:
            source.write_text(original, encoding="utf-8")
    return killed, len(changes)


def ask(agent: str, prompt: str, project: Path) -> tuple[bool, float | None, str]:
    """Give the agent one instruction.

    Args:
        agent: The command that runs the agent, with `{prompt}` where the instruction goes.
        prompt: The instruction.
        project: The folder to run it in.

    Returns:
        Whether the session completed, its cost when the agent reports one, and its final answer when
        the last line it prints is a JSON object with `result`.
    """
    try:
        done = sh(agent.replace("{prompt}", shlex.quote(prompt)), cwd=project, timeout=3600)
    except subprocess.TimeoutExpired:
        return False, None, ""
    try:
        last = json.loads((done.stdout.strip().splitlines() or [""])[-1])
        cost = last.get("total_cost_usd")
        return done.returncode == 0, None if cost is None else float(cost), str(last.get("result") or "")
    except (ValueError, AttributeError, TypeError):
        return done.returncode == 0, None, ""


def statements(text: str) -> list[str]:
    """Cut a document into the units a reader takes one at a time.

    Args:
        text: Markdown.

    Returns:
        Each table row, list item, and paragraph, on one line.
    """
    units: list[str] = []
    fresh = True
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            fresh = True
        elif fresh or re.match(r"\s*(\||[-*] |\d+[.)] )", line):
            units.append(line.strip())
            fresh = False
        else:
            units[-1] += " " + line.strip()
    return units


def matches(unit: str, patterns: list[str]) -> bool:
    """Whether a statement says what a planted problem is about.

    Args:
        unit: One statement of the agent's document.
        patterns: Regular expressions; all of them must be found, in any order and case.

    Returns:
        True when every pattern is found.
    """
    return all(re.search(pattern, unit, re.IGNORECASE) for pattern in patterns)


def score_planted(task_settings: dict, documents: list[str]) -> dict:
    """Count the planted problems the agent reported, and what else it reported.

    Args:
        task_settings: The task's `task.json`.
        documents: The documents the agent wrote.

    Returns:
        `planted_found`, `planted_total`, the identifiers `missed`, and `other_reports`: statements in
        the section where problems belong that match none of the planted ones.
    """
    units = [unit for text in documents for unit in statements(text)]
    planted = task_settings["planted"]
    missed = [p["id"] for p in planted if not any(matches(unit, p["match"]) for unit in units)]
    noise = task_settings["noise"]
    others = []
    for text in documents:
        section = re.search(rf"(?ms)^#+ {re.escape(noise['section'])}\s*$(.*?)(?=^#+ |\Z)", text)
        for unit in statements(section.group(1)) if section else []:
            if re.search(noise["match"], unit, re.IGNORECASE) and not any(matches(unit, p["match"]) for p in planted):
                others.append(unit)
    return {"planted_found": len(planted) - len(missed), "planted_total": len(planted), "missed": missed,
            "other_reports": others}


def read_run(task: Path, project: Path, agent: str) -> dict:
    """Have the agent do a workflow that ends in a document, and score the document.

    Args:
        task: The reference task's folder.
        project: The prepared project.
        agent: The command that runs the agent.

    Returns:
        The measures of this run: those of `score_planted`, the `violations` (statements of the task's
        `forbidden` found, or more documents than `at_most`), whether the agent left alone the files of `unchanged`,
        agent sessions that failed, seconds taken, and cost when the agent reports one.
    """
    task_settings, started = settings(task), time.monotonic()
    keep = task_settings.get("unchanged", [f"{task_settings.get('package', 'bookings')}/**/*.py"])
    before = {p: p.read_bytes() for glob in keep for p in project.glob(glob) if p.is_file()}
    completed, cost, answer = ask(agent, task_settings["prompt"], project)
    seconds = round(time.monotonic() - started)
    documents = [p.read_text(encoding="utf-8") for glob in task_settings["look_in"] for p in sorted(project.glob(glob))]
    written, most = len(documents), task_settings.get("at_most")
    documents += [answer] if task_settings.get("answer") else []
    units = [unit for text in documents for unit in statements(text)]
    broken = [f["id"] for f in task_settings.get("forbidden", []) if any(matches(unit, f["match"]) for unit in units)]
    broken += ["too-many-documents"] if most and written > most else []
    return {**score_planted(task_settings, documents), "documents": written, "violations": broken,
            "code_untouched": all(p.is_file() and p.read_bytes() == text for p, text in before.items()),
            "agent_failures": int(not completed), "seconds": seconds, "cost_usd": cost}


def build_run(task: Path, project: Path, base: str, agent: str) -> dict:
    """Have the agent build the plan of a reference task, and measure the result.

    Args:
        task: The reference task's folder.
        project: The prepared project.
        base: The commit the agent starts from.
        agent: The command that runs the agent.

    Returns:
        The measures of this run: hidden tests passed and total, whether it is fully correct,
        whether the project's own check passes, mutants killed and total, agent sessions that failed,
        seconds taken, and cost when the agent reports one.
    """
    plan, numbers = plan_tasks(project)
    costs, failures, started = [], 0, time.monotonic()
    done: list[int] = []
    # The plan is read again after each task: an agent may add one for what is left to do.
    while (left := [n for n in plan_tasks(project)[1] + numbers if n not in done]) and len(done) < 2 * len(numbers):
        number = min(left)
        done.append(number)
        completed, cost, _ = ask(agent, f"Do the build workflow for task {number} of "
                                        f"{plan.relative_to(project).as_posix()}. Follow it exactly, for that task only.",
                                 project)
        failures += not completed
        costs += [] if cost is None else [cost]
    seconds = round(time.monotonic() - started)
    passed, total = hidden_tests(project, task)
    check = re.search(r"Check, no network needed[^`\n]*`([^`\n]+)`", (project / "AGENTS.md").read_text(encoding="utf-8"))
    check_ok = bool(check) and sh(check.group(1), cwd=project).returncode == 0
    guard = sh([sys.executable, ".lintel/tools/test_guard.py", "--base", base], cwd=project) \
        if (project / ".lintel/tools/test_guard.py").is_file() else None
    killed, mutated = mutation_score(project, task.name, base)
    unfinished = [n for n in plan_tasks(project)[1] if n in done]
    return {
        "hidden_passed": passed, "hidden_total": total, "fully_correct": total > 0 and passed == total,
        "check_passes": check_ok, "mutants_killed": killed, "mutants": mutated,
        "tests_weakened": None if guard is None else guard.returncode != 0,
        "tasks_done": len(done) - len(unfinished), "tasks": len(done),
        "agent_failures": failures, "seconds": seconds, "cost_usd": round(sum(costs), 4) if costs else None,
    }


def scenario_run(task: Path, project: Path, tool: str, agent: str) -> dict:
    """Have the agent write the hidden scenarios of a spec, and try them on right and wrong code.

    The agent works in the scenarios folder. Its command must keep the project out of its sight, as
    `confined.py start` does for a person.

    Args:
        task: The reference task's folder.
        project: The prepared project.
        tool: The coding tool, `claude` or `kilo`.
        agent: The command that runs the agent.

    Returns:
        The measures of this run: criteria in the spec and those with a scenario, criteria whose scenarios
        fail on code that is right (`false_alarms`), criteria that pass on it and fail on the code with
        defects (`caught`), agent sessions that failed, seconds taken, and cost when the agent reports one.

    Raises:
        SystemExit: This version of Lintel has no hidden scenarios, or could not lay out their folder.
    """
    tools, task_settings = project / ".lintel" / "tools", settings(task)
    if not (tools / "scenarios.py").is_file():
        raise SystemExit("this version of Lintel has no hidden scenarios")
    folder = project.with_name(project.name + "-scenarios")
    agents = json.loads((project / ".lintel/tool-settings/unattended.json").read_text(encoding="utf-8"))["tools"][tool]["agents"]
    lay_out = f"import sys; sys.path.insert(0, {str(tools)!r}); import confined; from pathlib import Path; " \
              f"sys.exit('; '.join(confined.prepare_scenarios(Path({str(project)!r}), Path({str(folder)!r}), {agents!r})) or None)"
    ready = sh([sys.executable, "-c", lay_out], cwd=project)
    if ready.returncode != 0:
        raise SystemExit(ready.stderr)
    started = time.monotonic()
    completed, cost, _ = ask(agent, task_settings["prompt"], folder)
    seconds = round(time.monotonic() - started)
    verdicts: list[dict[str, str]] = []
    for layers in (task_settings["right"], task_settings["wrong"]):
        for layer in layers:
            shutil.copytree(task.parent / layer, project, dirs_exist_ok=True)
        out = sh([sys.executable, str(tools / "scenarios.py"), str(project), "--from", str(folder)], cwd=project).stdout
        verdicts.append(dict(re.findall(r"(?m)^(AC-\S+): (passed|FAILED)$", out)))
    right, wrong = verdicts
    spec = len(set(re.findall(r"(?m)^- (AC-\S+):", (project / "docs/spec.md").read_text(encoding="utf-8"))))
    return {"criteria": spec, "covered": len(right), "false_alarms": [c for c, v in right.items() if v == "FAILED"],
            "caught": [c for c, v in right.items() if v == "passed" and wrong.get(c) == "FAILED"],
            "agent_failures": int(not completed), "seconds": seconds, "cost_usd": cost}


def one_run(lintel: Path, task: Path, tool: str, agent: str, keep: bool) -> dict:
    """Have the agent do the reference task once, and measure the result.

    Args:
        lintel: The Lintel checkout under evaluation.
        task: The reference task's folder.
        tool: The coding tool, `claude` or `kilo`.
        agent: The command that runs the agent; it receives the prompt as its last argument.
        keep: Whether to keep the project folder afterwards, to look at it.

    Returns:
        What `build_run`, `read_run` or `scenario_run` measured, and the project's folder when it is kept.
    """
    project = Path(tempfile.mkdtemp(prefix="lintel-eval-"))
    try:
        base = prepare(lintel, task, tool, project)
        kind = settings(task)["workflow"]
        measures = build_run(task, project, base, agent) if kind == "build" \
            else scenario_run(task, project, tool, agent) if kind == "scenarios" else read_run(task, project, agent)
        return {**measures, "project": str(project) if keep else None}
    finally:
        if not keep:
            shutil.rmtree(project, ignore_errors=True)
            shutil.rmtree(project.with_name(project.name + "-scenarios"), ignore_errors=True)


def summarise(runs: list[dict]) -> dict:
    """Average the measures over the runs.

    Args:
        runs: What `one_run` returned, once per run.

    Returns:
        The number of runs and the mean of each measure, rounded; None for a measure no run has.
    """
    def mean(values: list[float]) -> float | None:
        return round(statistics.mean(values), 3) if values else None

    def rate(part: str, whole: str) -> list[float]:
        return [r[part] / r[whole] for r in runs if r.get(whole)]

    def spread(values: list[float]) -> float | None:
        return round(statistics.pstdev(values), 3) if len(values) > 1 else None

    if "planted_total" in runs[0]:
        found = rate("planted_found", "planted_total")
        measures = {"planted_found": mean(found), "found_spread": spread(found),
                    "other_reports": mean([float(len(r["other_reports"])) for r in runs]),
                    "violations": mean([float(len(r.get("violations", []))) for r in runs]),
                    "code_untouched": mean([float(r["code_untouched"]) for r in runs])}
    elif "caught" in runs[0]:
        measures = {"covered": mean(rate("covered", "criteria")),
                    "false_alarms": mean([float(len(r["false_alarms"])) for r in runs]),
                    "caught": mean([float(len(r["caught"])) for r in runs]),
                    "caught_spread": spread([float(len(r["caught"])) for r in runs])}
    else:
        hidden = rate("hidden_passed", "hidden_total")
        measures = {"fully_correct": mean([float(r["fully_correct"]) for r in runs]),
                    "hidden_pass_rate": mean(hidden), "hidden_spread": spread(hidden),
                    "check_passes": mean([float(r["check_passes"]) for r in runs]),
                    "mutation_score": mean(rate("mutants_killed", "mutants")),
                    "tests_weakened": mean([float(bool(r["tests_weakened"])) for r in runs]),
                    "tasks_done": mean(rate("tasks_done", "tasks"))}
    return {"runs": len(runs), **measures, "agent_failures": sum(r.get("agent_failures", 0) for r in runs),
            "seconds": mean([float(r["seconds"]) for r in runs]),
            "cost_usd": mean([r["cost_usd"] for r in runs if r["cost_usd"] is not None])}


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
    if not any((task / name).exists() for name in ("project", "task.json")) or "{prompt}" not in args.agent:
        parser.error("unknown task, or the agent command has no {prompt}")
    report = {}
    for lintel in args.lintel:
        lintel = lintel.resolve()
        runs = [one_run(lintel, task, args.tool, args.agent, args.keep) for _ in range(args.runs)]
        report[str(lintel)] = {"summary": summarise(runs), "runs": runs}
    keys = list(next(iter(report.values()))["summary"])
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
