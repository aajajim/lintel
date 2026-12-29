"""Install or update Lintel in a project.

Usage:
    python scripts/install.py <project> --profiles <id>[,<id>...] [--tools claude,kilo]
    python scripts/install.py <project> --add <id>[,<id>...]   (replaces the current one where only one is allowed)
    python scripts/install.py <project> --remove <id>[,<id>...]
    python scripts/install.py <project>            (update with the recorded selection)
    python scripts/install.py <project> --model build=<model> --model review=<model>
    python scripts/install.py <project> --check    (verify, change nothing)
    python .lintel/tools/check.py                  (in a project, without Lintel: verify owned files)
    python scripts/install.py --list

A profile id is `<slot>/<name>` for a stack profile (frontend/angular) and
`<kind>/<name>` for the others (rigor/regulated, delivery/staged-release,
pattern/outbox).

Everything the framework owns in a project is under .lintel/, plus the
workflows and agents in the folders each tool reads. Those files are replaced
on every run. Every other file, including all of docs/, belongs to the
project: it is created once and never overwritten.

The manifest records the sha256 of every owned file, so that the project can
verify them on its own with .lintel/tools/check.py (core/tools/check.py here).
The manifest also records what the project needs on a machine, for
.lintel/tools/ready.py, and the model each kind of agent uses, when chosen.
Templates under `templates/on-demand/` are not created in the project; they
are installed under .lintel/templates/ for a workflow to copy when needed.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

FRAMEWORK_VERSION = "1.3.0"
ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "core"
BUILTIN_PROFILES = ROOT / "profiles"
FRAMEWORK_DIR = Path(".lintel")
MANIFEST = FRAMEWORK_DIR / "manifest.json"
KINDS = ("stack", "rigor", "delivery", "pattern", "domain")
# Kinds of which a project holds exactly one, with the profile used when none is chosen.
SINGLE = {"rigor": "rigor/standard", "delivery": "delivery/continuous"}

# Where each tool looks for project-level skills and agents.
SKILL_DIRS = {
    "claude": Path(".claude") / "skills",
    "kilo": Path(".agents") / "skills",
}
AGENT_DIRS = {
    "claude": Path(".claude") / "agents",
    "kilo": Path(".kilo") / "agents",
}
ACCESS_LEVELS = ("read", "read-run", "write")

# What each tool is told to enforce itself, whatever the model decides. Written once to the
# tool's own settings file, which the project may extend; a copy the framework owns goes to
# .lintel/tool-settings/, and .lintel/tools/check.py reports a rule that has gone missing.
# Kept small on purpose: every enforced rule misfires sometimes and needs an owner.
PROTECTED_EDIT = [".lintel/**"]                      # refused: the framework's files
ASKED_EDIT = [".github/workflows/**", ".gitlab-ci.yml", "bitbucket-pipelines.yml", "Jenkinsfile"]  # CI: a person agrees
SECRET_READ = [".env", ".env.local", "secrets/**"]   # refused: never read
# What a confined agent's commands may reach: where packages come from.
REGISTRIES = ["pypi.org", "files.pythonhosted.org", "registry.npmjs.org", "repo.maven.apache.org", "repo1.maven.org",
              "services.gradle.org", "plugins.gradle.org", "api.nuget.org", "proxy.golang.org", "sum.golang.org",
              "index.crates.io", "static.crates.io", "rubygems.org"]
STOP_COMMAND = 'python "$CLAUDE_PROJECT_DIR/.lintel/tools/stop_check.py"'
SETTINGS_FILES = {"claude": Path(".claude") / "settings.json", "kilo": Path("kilo.jsonc")}
SETTINGS_REFERENCE = FRAMEWORK_DIR / "tool-settings"
# Commands Kilo Code runs without asking a person; it asks before any other, because its path rules do not
# hold for a shell command. The last rule that matches wins, so the refusals come after.
KILO_SHELL = {"*": "ask"} | dict.fromkeys(
    ["git status*", "git diff*", "git log*", "git show*", "git add *", "git commit *",
     *(f"{python} {script}" for python in ("python", "python3") for script in (".lintel/tools/*", "tools/check.py*"))],
    "allow") | {"*>*": "ask", "*confined.py start*": "ask", "git *--output*": "ask", "git commit *--no-verify*": "deny", "git commit -n*": "deny"}
# How to see that a coding tool is on a machine: its command, or its extension in the editor.
TOOL_NEEDS = {
    "claude": {"command": "claude", "extension": "anthropic.claude-code", "for": "the coding tool"},
    "kilo": {"command": "kilo", "extension": "kilocode.kilo-code", "for": "the coding tool"},
}
# The kinds of agent a model can be chosen for: the one that writes code, and those that judge or test it.
MODEL_ROLES = ("build", "review")


def tool_settings(tool: str) -> tuple[dict, list[dict]]:
    """The settings Lintel writes for a tool, and the rules it then expects to find there.

    Args:
        tool: `claude` or `kilo`.

    Returns:
        The settings document as a dictionary, and the rules, each with `at`, one of `has`, `is`
        or `mentions`, and `say`.

    Raises:
        InstallError: No settings are defined for the tool.
    """
    rules: list[dict] = []
    if tool == "claude":
        own = "./" + SETTINGS_FILES["claude"].as_posix()
        deny = [f"Edit(./{p})" for p in PROTECTED_EDIT] + [f"Read(./{p})" for p in SECRET_READ]
        deny.append("Bash(git commit *--no-verify*)")
        ask = [f"Edit(./{p})" for p in ASKED_EDIT] + [f"Edit({own})"]
        hook = [{"hooks": [{"type": "command", "command": STOP_COMMAND, "timeout": 900}]}]
        settings = {"permissions": {"deny": deny, "ask": ask}, "hooks": {"Stop": hook, "SubagentStop": hook}}
        rules += [{"at": ["permissions", "deny"], "has": r, "say": f"deny {r}"} for r in deny]
        rules += [{"at": ["permissions", "ask"], "has": r, "say": f"ask before {r}"} for r in ask]
        rules += [{"at": ["hooks", event], "mentions": ".lintel/tools/stop_check.py",
                   "say": f"{event} hook running .lintel/tools/stop_check.py"} for event in ("Stop", "SubagentStop")]
        return settings, rules
    if tool == "kilo":
        edit = {"*": "allow"} | {p: "deny" for p in PROTECTED_EDIT} | {p: "ask" for p in ASKED_EDIT}
        edit[SETTINGS_FILES["kilo"].as_posix()] = "ask"
        read = {"*": "allow"} | {p: "deny" for p in SECRET_READ}
        settings = {"$schema": "https://app.kilo.ai/config.json", "permission": {"edit": edit, "read": read, "bash": KILO_SHELL}}
        for kind, table in (("edit", edit), ("read", read)):
            rules += [{"at": ["permission", kind, p], "is": v, "say": f"{v} {kind} of {p}"}
                      for p, v in table.items() if p != "*"]
        return settings, rules
    raise InstallError(f"no settings are defined for tool '{tool}'")


def unattended_settings(tools: list[str]) -> str:
    """Give the file `.lintel/tools/confined.py` reads to open a tool nobody watches.

    In `settings`, `{hidden}` stands for the folders to hide and `{hosts}` for the hosts a person allows.
    A tool without `settings` has no sandbox of its own, and runs in a container. Each line was seen to
    hold in the real tool by tests/real_tools.py.

    Args:
        tools: The tools the project uses.

    Returns:
        Indented JSON: the `secret` paths, and under `tools`, for each one, its `command`, where it keeps
        its `agents`, which variables it needs (`keep_env`), and what its sandbox needs.
    """
    known = {
        "claude": {
            "command": ["claude", "--settings", "{settings}"],
            "keep_env": ["ANTHROPIC_", "CLAUDE_"],
            "settings": {
                "permissions": {"defaultMode": "dontAsk", "disableBypassPermissionsMode": "disable",
                                "blockReadsOutsideWorkingDirectories": True,
                                # The sandbox holds the shell. Without `Bash` here the tool refuses, with nobody
                                # to ask, any command it cannot read in full, such as one with `$?`.
                                "allow": ["Edit(./**)", "Bash"]},
                "sandbox": {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False,
                            "autoAllowBashIfSandboxed": True, "filesystem": {"denyRead": ["{hidden}"]},
                            "network": {"allowedDomains": [*REGISTRIES, "{hosts}"]}}},
            # Empty files its Linux sandbox lays over these paths while they do not exist.
            "masks": [".bash_profile", ".bashrc", ".gitconfig", ".gitmodules", ".idea", ".mcp.json", ".profile",
                      ".ripgreprc", ".vscode", ".zprofile", ".zshrc", ".claude",
                      *(f".claude/{name}" for name in ("agents", "commands", "hooks", "launch.json", "loop.md", "output-styles", "routines",
                                                       "scheduled_tasks.json", "settings.local.json", "workflows"))]},
        "kilo": {"command": ["kilo"], "keep_env": ["KILO_"], "prompt": ["run", "--auto"]},
    }
    chosen = {t: known[t] | {"agents": AGENT_DIRS[t].as_posix()} for t in tools}
    return json.dumps({"secret": [p.removesuffix("/**") for p in SECRET_READ], "tools": chosen}, indent=2) + "\n"


def session_places(tools: list[str]) -> str:
    """Say where each tool keeps its sessions, for `.lintel/tools/cost.py`.

    Args:
        tools: The tools the project uses.

    Returns:
        Indented JSON: for each tool the `kind` of store (`lines`, one file of JSON lines per session, or
        `database`, SQLite), its `path` in the home folder, and the environment `variable` that moves it,
        with what is left of the path `below` it then.
    """
    known = {
        "claude": {"kind": "lines", "path": ".claude/projects", "variable": "CLAUDE_CONFIG_DIR", "below": "projects"},
        "kilo": {"kind": "database", "path": ".local/share/kilo/kilo.db", "variable": "XDG_DATA_HOME", "below": "kilo/kilo.db"},
    }
    return json.dumps({t: known[t] for t in tools}, indent=2) + "\n"


def settings_text(tool: str) -> str:
    """Give the settings file Lintel writes for a tool.

    Args:
        tool: `claude` or `kilo`.

    Returns:
        The settings as indented JSON, ending with a newline.

    Raises:
        InstallError: No settings are defined for the tool.
    """
    return json.dumps(tool_settings(tool)[0], indent=2) + "\n"


def required_settings(tools: list[str]) -> dict:
    """Describe what the project-side check must find in each tool's settings file.

    Args:
        tools: The tools the project uses.

    Returns:
        Settings file path to `reference` (the copy Lintel owns) and `rules`; stored in the manifest.

    Raises:
        InstallError: No settings are defined for one of the tools.
    """
    return {SETTINGS_FILES[t].as_posix(): {"reference": (SETTINGS_REFERENCE / f"{t}.json").as_posix(),
                                           "rules": tool_settings(t)[1]} for t in tools}
# Templates in this subfolder are installed under .lintel/templates/, not created in the project.
ON_DEMAND = "on-demand"


def _load_check():
    """The project-side check, shared so that both compute hashes the same way."""
    spec = importlib.util.spec_from_file_location("lintel_check", CORE / "tools" / "check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_tool = _load_check()


OWNERSHIP_NOTE = """# .lintel

This folder belongs to Lintel, the framework this project is built with,
not to the project itself.

- Do not edit anything here. Every file is replaced when the installer
  runs. To change behaviour, change the selection of profiles (the
  `reprofile` workflow) or record a decision in `docs/decisions/`.
- `manifest.json` lists the installed profiles, the framework version and
  every file the framework owns, including the workflows and agents it
  placed in the folders the coding tools read.
- `profiles/` holds the conventions and checks of each installed profile,
  `lifecycle.md` the stages and standing rules, `catalogue.md` every
  profile that could be added, `tools/` the framework's and the profiles'
  scripts, `templates/` files a workflow copies into the project when it
  needs them.

Everything outside this folder and those tool folders is the project's:
`docs/` in particular holds only the project's own documents.

Commit this folder. `python .lintel/tools/check.py` fails if any file the
framework owns is missing or was changed by hand; it needs nothing but
Python, so put it in the project's check command and in CI. From a Lintel
checkout, `python <lintel>/scripts/install.py . --check` also reports files
that are out of date against that version.

`python .lintel/tools/status.py` writes `status.html`, a page showing where
the project stands: stages, criteria built and proved, each plan's tasks,
and what is waiting for a person. It reads `docs/` and the git history and
records nothing. Keep `status.html` out of git.

`python .lintel/tools/screens.py` writes `screens.html`, the screens drawn
before the code, to click through.

`python .lintel/tools/ready.py` says what a machine still lacks to work on
this project.

`python .lintel/tools/docs_check.py` checks `README.md` and
`docs/architecture.md` against the repository: links, paths, and the
architecture Map. `python .lintel/tools/spec_check.py` fails when the
approved spec, the plans and the tests no longer agree on their criteria.
`python .lintel/tools/test_guard.py` fails when a change
deletes, skips or weakens tests without a row in `docs/test-changes.md`.
Put all three in the project's check command.
`python .lintel/tools/change_size.py` measures a change in lines of logic,
leaving out tests, documents, comments and docstrings; reviews use it, and
`python .lintel/tools/risk.py`, which rates a change low, medium or high.
`python .lintel/tools/approval.py` says whether the pipeline may merge a
change without waiting for a person: never, until a person turns it on in
`docs/light-approval.md`.

`python .lintel/tools/confined.py start <tool>` opens a coding tool that
cannot write outside the project, read its secret files or reach a host
nobody allowed; `python .lintel/tools/confined.py` tells an agent whether it
is in such a session. `python .lintel/tools/scenarios.py` runs the hidden
scenarios, kept outside the project, and names the criteria that fail.

`python .lintel/tools/alerts.py` keeps one record per alert or ticket in
`docs/alerts/`; the `triage` workflow runs it. `python .lintel/tools/cost.py`
adds up what each plan cost, from the sessions the coding tool kept.

`tool-settings/` holds a copy of what Lintel wrote into each coding tool's
own settings file (`.claude/settings.json`, `kilo.jsonc`): the paths an
agent may not edit or read, and, where the tool can run one, the command
that holds an agent back while its uncommitted code fails the check
(`tools/stop_check.py`). `unattended.json` is what `confined.py` starts each
tool with; `sessions.json` says where each keeps its sessions. Those settings files are the project's to extend;
`check.py` reports a rule of Lintel's that is no longer in them.
"""


class InstallError(Exception):
    """A problem the user can fix; reported without a traceback."""


@dataclass
class Profile:
    """One profile found on disk.

    Attributes:
        path: The profile's folder.
        name: Its name, the last part of its id.
        kind: `stack`, `rigor`, `delivery` or `pattern`.
        version: The profile's own version.
        summary: One line saying what it adds.
        use_when: One line saying when to choose it.
        slot: For a stack profile, the part of the system it covers, such as `backend`.
        requires: Ids of profiles that must be selected with it.
        conflicts: Ids of profiles it cannot be selected with.
        source: `builtin`, or the extra folder it was found in.
        needs: The commands it needs on a machine, each with `command` and perhaps `mirror`, the
            command that says where packages come from.
        design_systems: For a front end, the ones to propose, each with `name`, `package`, `licence` and `use_when`.
    """

    path: Path
    name: str
    kind: str
    version: str
    summary: str
    use_when: str
    slot: str = ""
    requires: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    source: str = "builtin"
    needs: list[dict] = field(default_factory=list)
    design_systems: list[dict] = field(default_factory=list)

    @property
    def id(self) -> str:
        """The id used to select the profile: `<slot>/<name>` for a stack profile, `<kind>/<name>` otherwise."""
        return f"{self.slot if self.kind == 'stack' else self.kind}/{self.name}"

    @property
    def group(self) -> str:
        """The exclusive group this profile belongs to, or '' if several may coexist."""
        if self.kind == "stack":
            return self.slot
        return self.kind if self.kind in SINGLE else ""


def load_profile(folder: Path, source: str) -> Profile:
    """Read and validate one profile folder.

    Args:
        folder: The profile's folder, holding `profile.json` and `PROFILE.md`.
        source: Where the folder was found, recorded on the profile.

    Returns:
        The profile.

    Raises:
        InstallError: A file is missing, or the manifest is invalid.
    """
    manifest = folder / "profile.json"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InstallError(f"{manifest}: invalid JSON ({exc})") from exc
    for key in ("name", "kind", "version", "summary", "use_when"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise InstallError(f"{manifest}: '{key}' is required")
    if data["kind"] not in KINDS:
        raise InstallError(f"{manifest}: kind must be one of {', '.join(KINDS)}")
    if data["kind"] == "stack" and not data.get("slot"):
        raise InstallError(f"{manifest}: a stack profile needs a 'slot'")
    if data["kind"] == "stack" and data["slot"] in KINDS:
        raise InstallError(f"{manifest}: slot cannot be named {data['slot']}")
    for key, wanted in (("needs", {"command"}), ("design_systems", {"name", "package", "licence", "use_when"})):
        items = data.get(key, [])
        if not isinstance(items, list) or not all(isinstance(i, dict) and wanted <= set(i) for i in items):
            raise InstallError(f"{manifest}: each item of '{key}' needs {', '.join(sorted(wanted))}")
    if not (folder / "PROFILE.md").is_file():
        raise InstallError(f"{folder}: PROFILE.md is missing")
    return Profile(
        path=folder,
        name=data["name"],
        kind=data["kind"],
        version=data["version"],
        summary=data["summary"],
        use_when=data["use_when"],
        slot=data.get("slot", ""),
        requires=list(data.get("requires", [])),
        conflicts=list(data.get("conflicts", [])),
        source=source,
        needs=list(data.get("needs", [])),
        design_systems=list(data.get("design_systems", [])),
    )


def discover(extra_dirs: list[Path]) -> dict[str, Profile]:
    """Find every profile under the built-in folder and the extra ones.

    Args:
        extra_dirs: Folders given with `--profile-dir`.

    Returns:
        Profile id to profile.

    Raises:
        InstallError: A folder does not exist, a profile is invalid, or an id is defined twice.
    """
    found: dict[str, Profile] = {}
    roots = [(BUILTIN_PROFILES, "builtin")] + [(d, str(d)) for d in extra_dirs]
    for root, source in roots:
        if not root.is_dir():
            raise InstallError(f"profile directory not found: {root}")
        for manifest in sorted(root.rglob("profile.json")):
            profile = load_profile(manifest.parent, source)
            if profile.id in found:
                raise InstallError(
                    f"profile {profile.id} is defined twice: "
                    f"{found[profile.id].path} and {profile.path}"
                )
            found[profile.id] = profile
    return found


def checks_table_lacks_network_column(text: str) -> bool:
    """True if a profile document has a Checks table without a `Needs network` column.

    Args:
        text: The content of a `PROFILE.md`.

    Returns:
        False when the document has no Checks table, or the table has the column.
    """
    inside = False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line.strip() == "## Checks"
        elif inside and line.startswith("|"):
            return "Needs network" not in line
    return False


def validate_selection(ids: list[str], available: dict[str, Profile]) -> list[Profile]:
    """Check a selection and return its profiles in a stable order.

    Args:
        ids: The profile ids chosen.
        available: Every profile found, by id.

    Returns:
        The chosen profiles ordered by kind, then slot, then name.

    Raises:
        InstallError: An id is unknown, a requirement is missing, two profiles conflict, or two
            are chosen where only one is allowed.
    """
    unknown = [i for i in ids if i not in available]
    if unknown:
        raise InstallError(
            f"unknown profile(s): {', '.join(unknown)}. Run with --list to see the choices."
        )
    chosen = [available[i] for i in dict.fromkeys(ids)]
    groups: dict[str, str] = {}
    for profile in chosen:
        if profile.group:
            if profile.group in groups:
                raise InstallError(
                    f"only one {profile.group} profile is allowed: "
                    f"{groups[profile.group]} and {profile.id}"
                )
            groups[profile.group] = profile.id
    selected = {p.id for p in chosen}
    for profile in chosen:
        missing = [r for r in profile.requires if r not in selected]
        if missing:
            raise InstallError(f"{profile.id} requires {', '.join(missing)}")
        clash = [c for c in profile.conflicts if c in selected]
        if clash:
            raise InstallError(f"{profile.id} conflicts with {', '.join(clash)}")
    order = {kind: n for n, kind in enumerate(KINDS)}
    return sorted(chosen, key=lambda p: (order[p.kind], p.slot, p.name))


def parse_agent(path: Path) -> tuple[dict[str, str], str]:
    """Split a tool-neutral agent file into its frontmatter fields and its body.

    Args:
        path: The agent file.

    Returns:
        The fields (`name`, `description`, `access`) and the body.

    Raises:
        InstallError: The frontmatter or a field is missing, or `access` is not a known level.
    """
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise InstallError(f"{path}: missing frontmatter")
    head, _, body = text[4:].partition("\n---\n")
    fields: dict[str, str] = {}
    for line in head.splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    for key in ("name", "description", "access"):
        if key not in fields:
            raise InstallError(f"{path}: missing '{key}'")
    if fields["access"] not in ACCESS_LEVELS:
        raise InstallError(f"{path}: access must be one of {', '.join(ACCESS_LEVELS)}")
    return fields, body.lstrip("\n")


def render_agent(tool: str, fields: dict[str, str], body: str, models: dict[str, str] | None = None) -> str:
    """Write an agent with the frontmatter the given tool expects.

    Args:
        tool: `claude` or `kilo`.
        fields: The fields `parse_agent` returns.
        body: The agent's instructions.
        models: The model for each of `MODEL_ROLES`; an agent without one uses that of the session that starts it.

    Returns:
        The file's content for that tool.
    """
    access = fields["access"]
    model = (models or {}).get("build" if fields["name"] == "builder" else "review")
    head: list[str] = []
    if tool == "claude":
        head.append(f"name: {fields['name']}")
        head.append(f"description: {fields['description']}")
        if access == "read":
            head.append("tools: Read, Grep, Glob")
        elif access == "read-run":
            head.append("disallowedTools: Write, Edit, NotebookEdit")
    elif tool == "kilo":
        head.append(f"description: {fields['description']}")
        head.append("mode: subagent")
        if access == "read":
            head += ["permission:", "  edit: deny", "  bash:", '    "*": deny']
        elif access == "read-run":
            head += ["permission:", "  edit: deny"]
    if model:
        head.insert(1, f"model: {model}")
    return "---\n" + "\n".join(head) + "\n---\n\n" + body


def catalogue(available: dict[str, Profile], selected: set[str]) -> str:
    """Describe every available profile, marking the installed ones.

    Args:
        available: Every profile found, by id.
        selected: Ids of the profiles installed in the project.

    Returns:
        The text of `.lintel/profiles.md`.
    """
    lines = [
        "# Profile catalogue",
        "",
        "Every profile this installation can see. Installed ones are marked.",
        "To add one: record the decision, then run the installer with `--add <id>`.",
        "",
    ]
    titles = {"stack": "Stack", "rigor": "Rigor", "delivery": "Delivery", "pattern": "Data patterns", "domain": "Domain"}
    for kind in KINDS:
        rows = sorted((p for p in available.values() if p.kind == kind), key=lambda p: p.id)
        if not rows:
            continue
        lines += [f"## {titles[kind]}", "", "| Profile | Installed | What it is | Use when |", "|---|---|---|---|"]
        for p in rows:
            mark = "yes" if p.id in selected else ""
            lines.append(f"| `{p.id}` | {mark} | {p.summary} | {p.use_when} |")
        lines.append("")
    return "\n".join(lines)


def managed_files(
    tools: list[str], chosen: list[Profile], available: dict[str, Profile], models: dict[str, str] | None = None
) -> dict[Path, str]:
    """Build every framework-owned file as relative path -> content.

    Args:
        tools: The tools the project uses.
        chosen: The selected profiles, validated.
        available: Every profile found, for the catalogue.
        models: The model for each kind of agent, when chosen.

    Returns:
        Every file Lintel owns in the project, by path relative to the project.

    Raises:
        InstallError: Two sources provide the same workflow, agent, tool or file.
    """
    files: dict[Path, str] = {}
    docs = FRAMEWORK_DIR
    files[docs / "README.md"] = OWNERSHIP_NOTE
    files[docs / "LICENSE"] = (ROOT / "LICENSE").read_text(encoding="utf-8")
    files[docs / ".gitattributes"] = "* linguist-generated=true\n"
    files[docs / "lifecycle.md"] = (CORE / "lifecycle.md").read_text(encoding="utf-8")
    files[docs / "catalogue.md"] = catalogue(available, {p.id for p in chosen})
    for profile in chosen:
        text = (profile.path / "PROFILE.md").read_text(encoding="utf-8")
        header = f"<!-- profile {profile.id} version {profile.version} -->\n"
        files[docs / "profiles" / f"{profile.id.replace('/', '-')}.md"] = header + text

    sources = [("core", CORE)] + [(p.id, p.path) for p in chosen]
    skills: dict[str, tuple[str, Path]] = {}
    agents: dict[str, tuple[str, Path]] = {}
    for owner, base in sources:
        for skill in sorted((base / "workflows").glob("*/SKILL.md")):
            name = skill.parent.name
            if name in skills:
                raise InstallError(f"workflow '{name}' is provided by both {skills[name][0]} and {owner}")
            skills[name] = (owner, skill.parent)
        for agent in sorted((base / "agents").glob("*.md")):
            name = parse_agent(agent)[0]["name"]
            if name in agents:
                raise InstallError(f"agent '{name}' is provided by both {agents[name][0]} and {owner}")
            agents[name] = (owner, agent)
        tools_dir = base / "tools"
        for path in sorted(tools_dir.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                rel = FRAMEWORK_DIR / "tools" / path.relative_to(tools_dir)
                if rel in files:
                    raise InstallError(f"{rel.as_posix()} is provided twice, the second time by {owner}")
                files[rel] = path.read_text(encoding="utf-8")
        on_demand = base / "templates" / ON_DEMAND
        for path in sorted(on_demand.rglob("*")):
            if path.is_file():
                rel = FRAMEWORK_DIR / "templates" / path.relative_to(on_demand)
                if rel in files:
                    raise InstallError(f"{rel.as_posix()} is provided twice, the second time by {owner}")
                files[rel] = path.read_text(encoding="utf-8")
    files[SETTINGS_REFERENCE / "unattended.json"] = unattended_settings(tools)
    files[SETTINGS_REFERENCE / "sessions.json"] = session_places(tools)
    for tool in tools:
        files[SETTINGS_REFERENCE / f"{tool}.json"] = settings_text(tool)
        for name, (_, folder) in skills.items():
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    rel = SKILL_DIRS[tool] / name / path.relative_to(folder)
                    files[rel] = path.read_text(encoding="utf-8")
        for name, (_, path) in agents.items():
            fields, body = parse_agent(path)
            files[AGENT_DIRS[tool] / f"{name}.md"] = render_agent(tool, fields, body, models)
    return files


def file_hash(content: str) -> str:
    """The hash recorded in the manifest for a file the installer writes.

    Args:
        content: The file's text.

    Returns:
        The hash as lower-case hexadecimal.
    """
    return check_tool.content_hash(content.encode("utf-8"))


def prompt_selection(available: dict[str, Profile]) -> list[str]:
    """Ask for the selection, one group at a time.

    Args:
        available: Every profile found, by id.

    Returns:
        The ids chosen.

    Raises:
        InstallError: An answer is not one of the choices offered.
    """
    ids: list[str] = []
    slots = sorted({p.slot for p in available.values() if p.kind == "stack"})
    for group in slots + list(SINGLE):
        options = sorted(p for p in available if available[p].group == group)
        print(f"\n{group}:")
        for n, option in enumerate(options, 1):
            print(f"  {n}. {option}  {available[option].summary}")
        default = str(options.index(SINGLE[group]) + 1) if group in SINGLE else ""
        hint = f"Enter for {SINGLE[group]}" if group in SINGLE else "Enter for none"
        answer = input(f"  number ({hint}): ").strip() or default
        if answer:
            try:
                ids.append(options[int(answer) - 1])
            except (ValueError, IndexError) as exc:
                raise InstallError(f"not a valid choice: {answer}") from exc
    patterns = sorted(p for p in available if available[p].kind in ("pattern", "domain"))
    if patterns:
        print("\noptional profiles:")
        for n, option in enumerate(patterns, 1):
            print(f"  {n}. {option}  {available[option].summary}")
        answer = input("  numbers separated by commas (Enter for none): ").strip()
        for part in filter(None, (a.strip() for a in answer.split(","))):
            try:
                ids.append(patterns[int(part) - 1])
            except (ValueError, IndexError) as exc:
                raise InstallError(f"not a valid choice: {part}") from exc
    return ids


def split_ids(value: str | None) -> list[str]:
    """Split a comma-separated option.

    Args:
        value: The option's value, or None when it was not given.

    Returns:
        The items, trimmed, empty ones dropped.
    """
    return [v.strip() for v in (value or "").split(",") if v.strip()]


def chosen_models(asked: list[str], recorded: dict[str, str], tools: list[str]) -> dict[str, str]:
    """Work out which model each kind of agent uses.

    Args:
        asked: The values of `--model`, each `<role>=<model>`; an empty model forgets the choice.
        recorded: What the manifest holds.
        tools: The tools the project uses.

    Returns:
        The model by role, only for the roles that have one.

    Raises:
        InstallError: A role is unknown, a name cannot be a model's, or the project uses several tools,
            which name models differently.
    """
    models = dict(recorded)
    for item in asked:
        role, sep, model = (part.strip() for part in item.partition("="))
        if not sep or role not in MODEL_ROLES:
            raise InstallError(f"--model takes <role>=<model>, with a role among {', '.join(MODEL_ROLES)}; got '{item}'")
        if model and not re.fullmatch(r"[A-Za-z0-9][\w./:@\[\]-]*", model):
            raise InstallError(f"'{model}' cannot be the name of a model")
        models[role] = model
    models = {role: model for role, model in models.items() if model}
    if models and len(tools) > 1:
        raise InstallError("a model can be chosen for one coding tool only, since each names models its own way: "
                           "pass --tools with one, or forget the models with --model build= --model review=")
    return models


def run(args: argparse.Namespace) -> int:
    """Install, update or check Lintel in a project, as the arguments ask.

    Args:
        args: The parsed command line.

    Returns:
        0 when done, or when `--check` finds the project intact; 1 when `--check` finds problems.

    Raises:
        InstallError: The project or the selection is not valid.
    """
    extra = [Path(d).resolve() for d in args.profile_dir]

    if args.list:
        available = discover(extra)
        for kind in KINDS:
            for profile in sorted((p for p in available.values() if p.kind == kind), key=lambda p: p.id):
                print(f"{profile.id:<28} {profile.version:<8} {profile.summary}")
        return 0

    if args.project is None:
        raise InstallError("give the project directory, or --list")
    project: Path = args.project.resolve()
    if not project.is_dir():
        raise InstallError(f"{project} is not a directory")

    manifest_path = project / MANIFEST
    previous: dict = {}
    if manifest_path.is_file():
        try:
            previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise InstallError(f"{manifest_path}: invalid JSON ({exc})") from exc

    if not extra:
        extra = [Path(d) for d in previous.get("profile_dirs", [])]
    available = discover(extra)

    if args.check:
        if not previous:
            raise InstallError(f"{project} has no {MANIFEST.as_posix()}; nothing to check")
        if args.profiles is not None or args.add or args.remove or args.tools or args.model:
            raise InstallError("--check takes no selection; it verifies what is recorded")
    if args.profiles is not None:
        ids = split_ids(args.profiles)
    elif previous:
        ids = [p["id"] for p in previous.get("profiles", [])]
    elif sys.stdin.isatty():
        ids = prompt_selection(available)
    else:
        raise InstallError("new project: pass --profiles (see --list for the choices)")
    removed = split_ids(args.remove)
    not_installed = [r for r in removed if r not in ids]
    if not_installed:
        raise InstallError(f"cannot remove, not installed: {', '.join(not_installed)}")
    ids = [i for i in ids if i not in removed]
    replaced: list[tuple[str, str]] = []
    for new in split_ids(args.add):
        group = available[new].group if new in available else ""
        if group:
            for old in [i for i in ids if i != new and i in available and available[i].group == group]:
                ids.remove(old)
                replaced.append((old, new))
        ids.append(new)
    for kind, default in SINGLE.items():
        if not any(i.startswith(f"{kind}/") for i in ids):
            ids.append(default)
    chosen = validate_selection(ids, available)

    tools = split_ids(args.tools) if args.tools else previous.get("tools", ["claude", "kilo"])
    unknown = [t for t in tools if t not in SKILL_DIRS]
    if unknown:
        raise InstallError(f"unknown tool(s): {', '.join(unknown)}")

    models = chosen_models(args.model, previous.get("models", {}), tools)
    files = managed_files(tools, chosen, available, models)
    was_managed = {Path(p) for p in previous.get("managed", [])}

    if args.check:
        expected = {rel.as_posix(): file_hash(files[rel]) for rel in files if rel in was_managed}
        problems = check_tool.compare(project, expected, "modified or out of date")
        for rel in sorted(set(files) - was_managed):
            if not (project / rel).exists():
                problems.append(f"missing: {rel.as_posix()}")
        for rel in sorted(was_managed - set(files)):
            problems.append(f"no longer part of the framework: {rel.as_posix()}")
        problems += check_tool.settings_problems(project, required_settings(tools))
        recorded = previous.get("sha256")
        if not isinstance(recorded, dict):
            problems.append(
                "the manifest records no content hashes, so .lintel/tools/check.py cannot run; "
                "update the project once with the installer"
            )
        else:
            for rel, digest in sorted(expected.items()):
                if recorded.get(rel) != digest and f"modified or out of date: {rel}" not in problems:
                    problems.append(f"hash recorded in the manifest is out of date: {rel}")
        if previous.get("framework_version") != FRAMEWORK_VERSION:
            problems.append(
                f"installed by Lintel {previous.get('framework_version')}, this is {FRAMEWORK_VERSION}"
            )
        for problem in problems:
            print(problem)
        if problems:
            print(f"\n{len(problems)} problem(s). Run the installer without --check to restore.")
            return 1
        print(f"Lintel files in {project} are intact and up to date.")
        return 0

    written: list[Path] = []
    kept: list[Path] = []
    for rel, content in files.items():
        dst = project / rel
        if dst.exists() and rel not in was_managed:
            if dst.read_text(encoding="utf-8") != content:
                kept.append(rel)
                continue
        if not dst.exists() or dst.read_text(encoding="utf-8") != content:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(content, encoding="utf-8", newline="\n")
            written.append(rel)
    now_managed = sorted(set(files) - set(kept))

    deleted: list[Path] = []
    for rel in sorted(was_managed - set(files)):
        target = project / rel
        if target.is_file():
            target.unlink()
            deleted.append(rel)
            parent = target.parent
            while parent != project and not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent

    created: list[Path] = []
    for base in [CORE] + [p.path for p in chosen]:
        templates = base / "templates"
        for src in sorted(templates.rglob("*")):
            if src.is_file():
                rel = src.relative_to(templates)
                if rel.parts[0] == ON_DEMAND:
                    continue
                dst = project / rel
                # A document kept as a folder (docs/spec/) replaces its one-file form (docs/spec.md).
                if dst.suffix == ".md" and dst.with_suffix("").is_dir():
                    continue
                if not dst.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dst)
                    created.append(rel)

    # The tools' own settings files belong to the project: written when absent, never replaced.
    for tool in tools:
        target = project / SETTINGS_FILES[tool]
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(settings_text(tool), encoding="utf-8", newline="\n")
            created.append(SETTINGS_FILES[tool])
    settings_notes = check_tool.settings_problems(project, required_settings(tools))

    manifest = {
        "framework_version": FRAMEWORK_VERSION,
        "tools": tools,
        "profiles": [{"id": p.id, "version": p.version, "source": p.source} for p in chosen],
        "profile_dirs": [str(d) for d in extra],
        "managed": [p.as_posix() for p in now_managed],
        "sha256": {p.as_posix(): file_hash(files[p]) for p in now_managed},
        "required_settings": required_settings(tools),
        "needs": [TOOL_NEEDS[t] for t in tools] + [need | {"for": p.id} for p in chosen for need in p.needs],
        "models": models,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")

    print(f"Lintel {FRAMEWORK_VERSION} in {project}")
    print("Profiles: " + ", ".join(p.id for p in chosen))
    print(f"  {len(created)} project file(s) created, {len(written)} framework file(s) written, "
          f"{len(deleted)} removed")
    for old, new in replaced:
        print(f"  replaced {old} by {new}")
    for profile in chosen:
        text = (profile.path / "PROFILE.md").read_text(encoding="utf-8")
        if profile.kind == "stack" and checks_table_lacks_network_column(text):
            print(f"  note     {profile.id}: its Checks table has no `Needs network` column; "
                  "all its checks are treated as needing none and run in `check`")
    for note in settings_notes:
        print(f"  note     {note}")
    for rel in created:
        print(f"  created  {rel.as_posix()}")
    for rel in deleted:
        print(f"  removed  {rel.as_posix()}")
    for rel in kept:
        print(f"  kept     {rel.as_posix()} (exists and is not the framework's; not replaced)")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the installer from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 done, 1 `--check` found problems, 2 the request cannot be carried out.
    """
    parser = argparse.ArgumentParser(
        description="Install or update Lintel in a project.",
        epilog="Run with --list to see the available profiles.",
    )
    parser.add_argument("project", type=Path, nargs="?", help="project directory")
    parser.add_argument("--profiles", help="full selection, comma-separated profile ids")
    parser.add_argument("--add", help="profile ids to add to the current selection")
    parser.add_argument("--remove", help="profile ids to remove from the current selection")
    parser.add_argument("--tools", help="comma-separated: " + ", ".join(sorted(SKILL_DIRS)))
    parser.add_argument("--model", action="append", default=[], metavar="ROLE=MODEL",
                        help="the model of the agents that build, or that review; may be repeated")
    parser.add_argument(
        "--profile-dir", action="append", default=[], metavar="DIR",
        help="extra folder containing profiles; may be repeated",
    )
    parser.add_argument("--check", action="store_true",
                        help="verify the framework's files in the project; write nothing")
    parser.add_argument("--list", action="store_true", help="list available profiles and exit")
    args = parser.parse_args(argv)
    try:
        return run(args)
    except InstallError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
