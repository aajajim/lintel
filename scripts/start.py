"""Set a project up: ask what it needs once, write the answers down, install what fits.

Usage:
    python scripts/start.py <folder>                      ask, then create or set up the project
    python scripts/start.py <folder> --company <folder>   take a company's usual answers, ask the rest
    python scripts/start.py <folder> --yes                ask nothing: the usual answer to each question
    python scripts/start.py <folder>                      again, after editing docs/setup.md: apply it

The answers go to `docs/setup.md` in the project, a table people and agents
read. It is the project's: this script writes it once, and later only reads
it. A starter is copied when the folder is new and one suits the answers;
otherwise Lintel alone is installed and `/skeleton` builds the rest. Then it
says what the machine lacks (`.lintel/tools/ready.py`) and what to do next.

A company's folder holds a `setup.md` with the same table and only the rows
it decides, and may hold `profiles/`, used as `install.py --profile-dir`, and
`files/`, copied into a new project over what the starter brings. Never write
a password or a key in any of them.

Exit codes: 0 set up, whatever the machine lacks; 2 the request cannot be carried out.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import install
import new_project

sys.path.insert(0, str(install.CORE / "tools"))

import ready  # noqa: E402
import status  # noqa: E402

SETUP = Path("docs") / "setup.md"
NONE = "none"
SAME = "same as the session"
OWN_QUESTION = {"frontend": "Front end", "backend": "Back end", "database": "Main database"}
TOOLS = {"claude": "Claude Code", "kilo": "Kilo Code"}
# Entries for the editor's `Run Task` menu.
TASKS = {"version": "2.0.0", "tasks": [
    {"label": "Lintel: where the project stands", "type": "shell", "command": "python .lintel/tools/status.py --text", "problemMatcher": []},
    {"label": "Lintel: show the screens", "type": "shell", "command": "python .lintel/tools/screens.py", "problemMatcher": []},
    {"label": "Lintel: check this machine", "type": "shell", "command": "python .lintel/tools/ready.py", "problemMatcher": []},
]}
HEAD = """# Setup

What was chosen when this project was set up. People and agents read it;
`/skeleton` asks only what it leaves open. After changing an answer, run
Lintel's `scripts/start.py` on the project again. Never write a password or a
key here.

| Choice | Answer |
|---|---|
"""


@dataclass
class Question:
    """One choice to make.

    Attributes:
        label: Its name in `docs/setup.md`.
        text: What the person is asked.
        options: Each possible answer, with a few words about it.
        default: The answer when the person presses Enter.
        free: Whether an answer that is not among the options is accepted.
        many: Whether several options may be chosen.
    """

    label: str
    text: str
    options: list[tuple[str, str]] = field(default_factory=list)
    default: str = NONE
    free: bool = False
    many: bool = False

    def understand(self, typed: str) -> str | None:
        """Turn what was typed into an answer.

        Args:
            typed: Numbers, the name of an option, or any text for a free question.

        Returns:
            The answer, or None when it is not one.
        """
        typed = " ".join(typed.replace("|", "/").split())
        if not typed:
            return self.default
        chosen = []
        names = {value.lower(): value for value, _ in self.options} | {NONE: NONE}
        for part in (p.strip() for p in typed.split(",")) if self.many else [typed]:
            if part.isdecimal() and self.options:
                if not 1 <= int(part) <= len(self.options):
                    return None
                chosen.append(self.options[int(part) - 1][0])
            elif part.lower() in names:
                chosen.append(names[part.lower()])
            elif self.free:
                chosen.append(part)
            else:
                return None
        return ", ".join(dict.fromkeys(chosen))


def questions(available: dict[str, install.Profile], answers: dict[str, str]) -> list[Question]:
    """List the questions that apply, given the answers so far.

    Args:
        available: Every profile found, by id.
        answers: What is answered already, by label.

    Returns:
        The questions in order; those that depend on an answer appear once it is given.
    """
    def of(*groups: str) -> list[tuple[str, str]]:
        return sorted((p.id, p.summary) for p in available.values() if p.group in groups)

    asked = [Question("Front end", "What will the screens be built with?", of("frontend"))]
    front = available.get(answers.get("Front end", ""))
    if front:
        systems = [(d["name"], f"{d['use_when']} ({d['package']}, {d['licence']})") for d in front.design_systems]
        asked.append(Question("Design system", "Which design system? Choose one, or type the name of your own.", systems,
                              systems[0][0] if systems else NONE, free=True))
    others = {p.slot for p in available.values() if p.kind == "stack"} - set(OWN_QUESTION)
    asked += [
        Question("Back end", "What will the service be built with?", of("backend")),
        Question("Main database", "Where will the application keep its own data?", of("database")),
        Question("Services", "Which of these will it use? Several numbers, separated by commas.", of(*others), many=True),
        Question("Other systems", "What else will it read from or need, in a few words? For example: Hive read-only, "
                 "a NAS folder, email, scheduled jobs.", free=True),
        Question("Code host", "Where is the code kept?", [("GitHub", ""), ("Bitbucket Data Center", ""), ("Bitbucket Cloud", ""),
                                                          ("GitLab", "")], "GitHub", free=True),
        Question("CI", "What runs the checks on each change?", [("GitHub Actions", ""), ("Jenkins", ""), ("GitLab CI", "")],
                 "GitHub Actions" if answers.get("Code host", "GitHub") == "GitHub" else "not decided", free=True),
        Question("Hosting", "Where will it run?", [("One Linux machine", "with containers"), ("OpenShift", ""), ("Kubernetes", "")],
                 "not decided", free=True),
        Question("Rigor", "How strict should the checks be?", of("rigor"), install.SINGLE["rigor"]),
        Question("Delivery", "How do changes reach production?", of("delivery"), install.SINGLE["delivery"]),
        Question("Containers on this machine", "Which command runs containers here?", [("podman", ""), ("docker", "")]),
        Question("Package mirror", "Must packages come from an internal mirror? Give its web address, without a password.", free=True),
        Question("Images", "Which image registry and base images must be used?", default="no rule", free=True),
        Question("Coding tool", "Which coding tool do you use?", [*((name, "") for name in TOOLS.values()), ("both", "")], "both"),
    ]
    if answers.get("Coding tool") in TOOLS.values():
        hint = " Type its name as your coding tool writes it, or press Enter to use the session's model."
        asked += [
            Question("Model for building", "Which model should the agents that write code use?" + hint, default=SAME, free=True),
            Question("Model for reviewing", "Which model should the agents that review use?" + hint, default=SAME, free=True),
        ]
    return asked


def put(question: Question) -> str:
    """Ask a person one question, again until the answer is one.

    Args:
        question: The question.

    Returns:
        The answer.

    Raises:
        InstallError: There is nobody to answer.
    """
    print(f"\n{question.label}. {question.text}")
    for number, (value, note) in enumerate(question.options, 1):
        print(f"  {number}. {value}{'  ' + note if note else ''}")
    while True:
        try:
            answer = question.understand(input(f"  [{question.default}] "))
        except EOFError as error:
            raise install.InstallError("nobody answered; pass --yes to take the usual answers") from error
        if answer is not None:
            return answer
        print("  That is not one of the choices.")


def fill(available: dict[str, install.Profile], known: dict[str, str], usual: dict[str, str],
         ask: Callable[[Question], str]) -> dict[str, str]:
    """Answer every question that applies.

    Args:
        available: Every profile found, by id.
        known: Answers that are not asked again.
        usual: Answers to propose in place of a question's own default.
        ask: Gives the answer to a question that is left.

    Returns:
        The answers by label, in the order they were asked.

    Raises:
        InstallError: A known answer is not possible, or its label is not one of a question.
    """
    possible = {q.label: q for q in questions(available, known | {"Coding tool": next(iter(TOOLS.values()))})}
    unknown = sorted(set(known) - set(possible) - {"Design system"})
    if unknown:
        raise install.InstallError(f"unknown choice(s): {', '.join(unknown)}. The choices are: {', '.join(possible)}")
    for label in (label for label in known if label in possible):
        if possible[label].understand(known[label]) is None:
            raise install.InstallError(f"'{known[label]}' is not a choice for {label}: "
                                       f"{', '.join(value for value, _ in possible[label].options)} or {NONE}")
    answers: dict[str, str] = {}
    while True:
        asked = questions(available, answers)
        question = next((q for q in asked if q.label not in answers), None)
        if question is None:
            return answers
        question.default = usual.get(question.label, question.default)
        answers[question.label] = question.understand(known.get(question.label, "")) if question.label in known else ask(question)


def table(path: Path) -> dict[str, str]:
    """Read a table of answers.

    Args:
        path: A `setup.md`.

    Returns:
        The answers by label, rows without one left out.
    """
    return {row[0]: row[1] for row in status.table_rows(status.read(path)) if len(row) > 1 and row[1]}


def recorded(project: Path) -> dict:
    """Read what an earlier installation recorded.

    Args:
        project: The project's folder.

    Returns:
        The manifest, empty when there is none.

    Raises:
        InstallError: The manifest is not valid JSON.
    """
    try:
        return json.loads(status.read(project / install.MANIFEST) or "{}")
    except json.JSONDecodeError as error:
        raise install.InstallError(f"{project / install.MANIFEST}: invalid JSON ({error})") from error


def usual_answers(manifest: dict, available: dict[str, install.Profile]) -> dict[str, str]:
    """Turn an existing installation into the answers to propose.

    Args:
        manifest: What it recorded.
        available: Every profile found, by id.

    Returns:
        Answers by label.
    """
    if not manifest:
        return {}
    chosen = [available[p["id"]] for p in manifest.get("profiles", []) if p["id"] in available]
    usual = {OWN_QUESTION[p.slot]: p.id for p in chosen if p.slot in OWN_QUESTION}
    usual |= {p.kind.capitalize(): p.id for p in chosen if p.kind in install.SINGLE}
    usual["Services"] = ", ".join(p.id for p in chosen if p.kind == "stack" and p.slot not in OWN_QUESTION) or NONE
    tools = manifest.get("tools", [])
    usual["Coding tool"] = TOOLS.get(tools[0], "both") if len(tools) == 1 else "both"
    return usual


def selection(answers: dict[str, str], manifest: dict, available: dict[str, install.Profile]) -> list[str]:
    """List the profiles the answers ask for.

    Args:
        answers: The answers by label.
        manifest: What an earlier installation recorded; its patterns and domains are kept.
        available: Every profile found, by id.

    Returns:
        Profile ids.

    Raises:
        InstallError: They cannot be installed together.
    """
    ids = [i for label in (*OWN_QUESTION.values(), "Services", "Rigor", "Delivery") for i in install.split_ids(answers[label]) if i != NONE]
    ids += [p["id"] for p in manifest.get("profiles", []) if p["id"].startswith(("pattern/", "domain/"))]
    install.validate_selection(ids, available)
    return ids


def fitting_starter(answers: dict[str, str], ids: list[str]) -> Path | None:
    """Find a starter that suits the answers.

    Args:
        answers: The answers by label.
        ids: The profiles they ask for.

    Returns:
        Its folder, or None. Every profile it is built for is asked for, and every answer it names is the one given.
    """
    for about in sorted(new_project.STARTERS.glob("*/starter.json")):
        starter = json.loads(about.read_text(encoding="utf-8"))
        fits = starter.get("fits")
        if fits and set(starter["profiles"]) <= set(ids) and all(answers.get(k) == v for k, v in fits.items()):
            return about.parent
    return None


def install_options(answers: dict[str, str], ids: list[str], extra: list[Path]) -> list[str]:
    """Write the arguments for `install.py`.

    Args:
        answers: The answers by label.
        ids: The profiles to install.
        extra: Folders with more profiles.

    Returns:
        The arguments, without the project.
    """
    tools = [key for key, name in TOOLS.items() if answers["Coding tool"] in (name, "both")]
    options = ["--profiles", ",".join(ids), "--tools", ",".join(tools)]
    for role, label in (("build", "Model for building"), ("review", "Model for reviewing")):
        model = answers.get(label, NONE)
        options += ["--model", f"{role}={'' if model in (NONE, SAME) else model}"]
    return options + [part for folder in extra for part in ("--profile-dir", str(folder))]


def quietly(action: Callable[[], object]) -> object:
    """Do something that prints a lot, and show only what a person has to read.

    Args:
        action: What to do.

    Returns:
        What it returned.
    """
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        result = action()
    print("\n".join(line for line in said.getvalue().splitlines() if line.startswith(("Lintel ", "Profiles: ", "  note", "  kept", "  replaced"))))
    return result


def set_up(project: Path, company: Path | None, ask: Callable[[Question], str]) -> None:
    """Set the project up.

    Args:
        project: Its folder, which may not exist yet.
        company: The folder of a company's usual answers.
        ask: Gives the answer to a question that is left.

    Raises:
        InstallError: An answer, a folder or the installation is not possible.
    """
    if project.exists() and not project.is_dir():
        raise install.InstallError(f"{project} is not a folder")
    manifest = recorded(project)
    extra = [Path(d) for d in manifest.get("profile_dirs", [])]
    known = table(project / SETUP)
    written = bool(known)
    if written:
        print(f"{SETUP.as_posix()} holds the answers; nothing is asked. Edit it and run this again to change one.")
    if company:
        if not (company / "setup.md").is_file():
            raise install.InstallError(f"{company} has no setup.md")
        decided = table(company / "setup.md")
        if (company / "profiles").is_dir():
            extra = list(dict.fromkeys([*extra, company / "profiles"]))
        if not written:
            known = decided
            print("Decided by the company: " + "; ".join(f"{k}: {v}" for k, v in decided.items()))
    available = install.discover(extra)
    answers = fill(available, known, usual_answers(manifest, available), (lambda q: q.default) if written else ask)
    ids = selection(answers, manifest, available)
    options = install_options(answers, ids, extra)

    fresh = not project.exists() or not any(project.iterdir())
    starter = fitting_starter(answers, ids) if fresh else None
    print()
    if starter:
        print(f"Starting from {starter.name}: a small application that already passes its checks and deploys.")
        parts = [i for i in ids if new_project.part_folder(starter, i).is_dir()]
        if parts:
            print(f"With its working code for {', '.join(parts)}.")
        quietly(lambda: new_project.create(project, starter, None, options, parts))
    else:
        project.mkdir(parents=True, exist_ok=True)
        if quietly(lambda: install.main([str(project), *options])) != 0:
            raise install.InstallError("Lintel could not be installed")
        if ready.ask("git", "rev-parse", "--git-dir", cwd=project)[0] not in (0, 127):
            subprocess.run(["git", "-C", str(project), "init", "--quiet", "--initial-branch", "main"], check=True)
    if fresh and company and (company / "files").is_dir():
        shutil.copytree(company / "files", project, dirs_exist_ok=True)
        print("Added the company's own files.")
    if not written:
        rows = "".join(f"| {label} | {answer} |\n" for label, answer in answers.items())
        (project / SETUP).write_text(HEAD + rows, encoding="utf-8", newline="\n")
    tasks = project / ".vscode" / "tasks.json"
    if answers["Coding tool"] != TOOLS["claude"] and not tasks.exists():
        tasks.parent.mkdir(exist_ok=True)
        tasks.write_text(json.dumps(TASKS, indent=2) + "\n", encoding="utf-8", newline="\n")

    print("\nThis machine:")
    ready.main([str(project)])
    step = status.collect(project)["next"]
    print(f"\nThe answers are in {project / SETUP}.\nNext, open the project in your coding tool: {step['do']}. {step['why']}\n"
          "Use your strongest model for /frame, /domain, /spec and /plan: they decide what is built.\n"
          "To see where the project stands: python .lintel/tools/status.py")


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(description="Set a project up: ask once, write the answers down, install what fits.")
    parser.add_argument("project", type=Path, help="the project's folder; it is created when missing")
    parser.add_argument("--company", type=Path, metavar="FOLDER", help="a folder with the company's setup.md, and perhaps profiles/ and files/")
    parser.add_argument("--yes", action="store_true", help="ask nothing; take the usual answers")
    args = parser.parse_args(argv)
    try:
        set_up(args.project.resolve(), args.company.resolve() if args.company else None, (lambda q: q.default) if args.yes else put)
    except install.InstallError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
