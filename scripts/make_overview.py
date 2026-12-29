"""Regenerate the diagrams shown in the README, in assets/.

Run after any change to the lifecycle, the workflows, the agents, the
profile kinds or the delivery paths:
    python scripts/make_overview.py

Six figures, one idea each: lifecycle.svg, daily-loop.svg,
enforcement.svg, staged-release.svg, profiles.svg, status.svg. Never edit the SVG files by
hand.
"""
import pathlib

INK = "#1F2328"
MUTED = "#57606A"
AMBER = "#9A6700"
LINE = "#57606A"
W = 1200
FONT = "-apple-system, Segoe UI, Helvetica, Arial, sans-serif"
ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"


class Figure:
    """One SVG figure with a white rounded background.

    Args:
        name: The file name under `assets/`.
        height: The figure's height; the width is fixed.
        title: The accessible title.
        desc: The accessible description, a sentence saying what the figure shows.
    """

    def __init__(self, name, height, title, desc):
        self.name = name
        self.o = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" font-family="{FONT}" role="img" aria-labelledby="t d">',
            f'<title id="t">{title}</title>',
            f'<desc id="d">{desc}</desc>',
            f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{LINE}"/></marker></defs>',
            f'<rect x="0" y="0" width="{W}" height="{height}" rx="14" fill="#FFFFFF"/>',
        ]

    def text(self, x, y, s, size=14, weight=400, fill=INK, anchor="middle"):
        """Add a line of text.

        Args:
            x: Horizontal position of the anchor.
            y: Position of the baseline.
            s: The text, already escaped for XML.
            size: Font size.
            weight: Font weight, 400 for regular.
            fill: Text colour.
            anchor: `start`, `middle` or `end`.
        """
        self.o.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>')

    def box(self, x, y, w, h, fill, stroke, rx=10, dash=False):
        """Add a rounded rectangle.

        Args:
            x: Left edge.
            y: Top edge.
            w: Width.
            h: Height.
            fill: Fill colour.
            stroke: Border colour.
            rx: Corner radius.
            dash: Whether the border is dashed, for something optional.
        """
        extra = ' stroke-dasharray="5 4"' if dash else ""
        self.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{extra}/>')

    def arrow(self, x1, y1, x2, y2):
        """Add a straight arrow.

        Args:
            x1: Start, horizontal.
            y1: Start, vertical.
            x2: Tip, horizontal.
            y2: Tip, vertical.
        """
        self.o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="1.5" marker-end="url(#a)"/>')

    def raw(self, s):
        """Add an SVG fragment as it is.

        Args:
            s: The fragment.
        """
        self.o.append(s)

    def write(self):
        """Write the figure to `assets/` and print its path."""
        ASSETS.mkdir(exist_ok=True)
        out = ASSETS / self.name
        out.write_text("\n".join(self.o + ["</svg>"]) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {out}")


def lifecycle():
    """Draw and write the figure of the lifecycle stages."""
    f = Figure("lifecycle.svg", 196, "Lifecycle",
               "Eight stages in a row: Frame, Domain, Spec, Design, Skeleton, Build, Ship, Evolve. Each names the artifact it produces. A dashed arrow loops from Evolve back to Spec for each new change.")
    stages = [
        ("1 Frame", "brief", "problem, users"),
        ("2 Domain", "glossary, rules", "invariants, actors"),
        ("3 Spec", "spec", "testable criteria"),
        ("4 Design", "screens", "decisions, contracts"),
        ("5 Skeleton", "empty app, CI", "README, architecture"),
        ("6 Build", "code and tests", "one task a session"),
        ("7 Ship", "release", "verified, reversible"),
        ("8 Evolve", "results, changes", "against brief, spec"),
    ]
    pw, gap, x0, y0, ph = 124, 20, 34, 64, 48
    cx = []
    for i, (n, a, b) in enumerate(stages):
        x = x0 + i * (pw + gap)
        cx.append(x + pw / 2)
        f.box(x, y0, pw, ph, "#E6EEFB", "#3B6FD4", rx=24)
        f.text(x + pw / 2, y0 + 30, n, 15, 600)
        f.text(x + pw / 2, y0 + 72, a, 12.5, 600, MUTED)
        f.text(x + pw / 2, y0 + 90, b, 12.5, 400, MUTED)
        if i < len(stages) - 1:
            f.arrow(x + pw + 2, y0 + ph / 2, x + pw + gap - 3, y0 + ph / 2)
    ly = 32
    f.raw(f'<path d="M{cx[-1]} {y0 - 2} V{ly} H{cx[2]} V{y0 - 4}" fill="none" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="5 4" marker-end="url(#a)"/>')
    mx = (cx[2] + cx[-1]) / 2
    f.raw(f'<rect x="{mx - 70}" y="{ly - 11}" width="140" height="22" fill="#FFFFFF"/>')
    f.text(mx, ly + 5, "each new change", 12.5, 400, MUTED)
    f.write()


def daily_loop():
    """Draw and write the figure of the daily loop: plan, run, review, retro, ship."""
    f = Figure("daily-loop.svg", 290, "Daily loop",
               "Five steps in a row: plan, run, review, retro, ship. A person approves the plan, tries what was built, approves the merge and triggers production. Below, the amend path for a change of direction: impact analysis, the person chooses an option, documents are updated, a rework plan is written, then run. Last, the measure path after a release: production results are compared with the brief, the person confirms them, a gap becomes a proposed change, the person approves it, then plan.")
    bw, bh, bg, bx0, by = 184, 64, 54, 34, 24
    loop = [
        ("plan", "tasks, interfaces, size", "you approve the plan"),
        ("run", "fresh agent per task, check", "stops after two failures"),
        ("review", "tests, security, a record", "you try it, then approve"),
        ("retro", "repeated problem, new check", "lessons recorded"),
        ("ship", "full check, scans, pipeline", "you trigger production"),
    ]
    for i, (n, a, g) in enumerate(loop):
        x = bx0 + i * (bw + bg)
        f.box(x, by, bw, bh, "#F6F8FA", "#8C959F")
        f.text(x + bw / 2, by + 27, n, 15, 600)
        f.text(x + bw / 2, by + 48, a, 12.5, 400, MUTED)
        human = g.startswith("you")
        f.text(x + bw / 2, by + bh + 22, g, 12.5, 600 if human else 400, AMBER if human else MUTED)
        if i < len(loop) - 1:
            f.arrow(x + bw + 4, by + bh / 2, x + bw + bg - 4, by + bh / 2)
    ay = 140
    f.box(32, ay, 1136, 56, "#FFFFFF", "#8C959F", dash=True)
    f.raw(f'<text x="52" y="{ay + 34}" font-size="13.5" fill="{INK}"><tspan font-weight="700" font-size="15">amend</tspan><tspan dx="10" fill="{MUTED}">when the brief or spec changes after building:</tspan><tspan dx="10">impact analysis</tspan><tspan dx="7" fill="{MUTED}">→</tspan><tspan dx="7" font-weight="600" fill="{AMBER}">you choose an option</tspan><tspan dx="7" fill="{MUTED}">→</tspan><tspan dx="7">brief, spec, decisions, plans updated</tspan><tspan dx="7" fill="{MUTED}">→</tspan><tspan dx="7">rework plan</tspan><tspan dx="7" fill="{MUTED}">→</tspan><tspan dx="7">run</tspan></text>')
    my = ay + 68
    f.box(32, my, 1136, 56, "#FFFFFF", "#8C959F", dash=True)
    f.raw(f'<text x="52" y="{my + 34}" font-size="13.5" fill="{INK}"><tspan font-weight="700" font-size="15">measure</tspan><tspan dx="10" fill="{MUTED}">some time after a release:</tspan><tspan dx="10">production results against the brief</tspan><tspan dx="7" fill="{MUTED}">→</tspan><tspan dx="7" font-weight="600" fill="{AMBER}">you confirm them</tspan><tspan dx="7" fill="{MUTED}">→</tspan><tspan dx="7">a gap becomes a proposed change</tspan><tspan dx="7" fill="{MUTED}">→</tspan><tspan dx="7" font-weight="600" fill="{AMBER}">you approve it</tspan><tspan dx="7" fill="{MUTED}">→</tspan><tspan dx="7">plan</tspan></text>')
    f.write()


def staged_release():
    """Draw and write the figure of a staged release, from candidate to production."""
    f = Figure("staged-release.svg", 292, "Staged release",
               "Three environments: DEV, UAT and PROD. A release is cut from DEV, built once and deployed to UAT with a test book. Users test, answer and attach screenshots; fixes and retest rounds follow. After a named sign-off the same package is promoted to PROD. A hotfix path goes from the production tag through UAT and back to the main branch.")
    bw, bh, by = 300, 170, 28
    xs = [40, 450, 860]
    envs = [
        ("DEV", "development", ["every merge to main is deployed", "synthetic data", "agents: full access"], "#F6F8FA", "#8C959F"),
        ("UAT", "acceptance by users", ["users follow the test book", "answer, comment, attach screenshots", "fixes, then retest rounds", "agents: through the pipeline only"], "#FFF8C5", "#BF8700"),
        ("PROD", "live", ["runs the last accepted release", "verified after the switch-over", "rollback rehearsed beforehand", "agents: no access"], "#E6F4EA", "#2DA44E"),
    ]
    for x, (name, sub, lines, fill, stroke) in zip(xs, envs):
        f.box(x, by, bw, bh, fill, stroke)
        f.text(x + 20, by + 34, name, 18, 700, anchor="start")
        f.text(x + 20 + len(name) * 13 + 8, by + 34, sub, 13, 400, MUTED, "start")
        for j, line in enumerate(lines):
            f.text(x + 20, by + 66 + j * 24, line, 13, 400, INK if not line.startswith("agents") else MUTED, "start")
    mid = by + bh / 2
    f.arrow(xs[0] + bw + 6, mid, xs[1] - 6, mid)
    f.text((xs[0] + bw + xs[1]) / 2, mid - 30, "release", 13, 700)
    f.text((xs[0] + bw + xs[1]) / 2, mid - 12, "build once", 12, 400, MUTED)
    f.text((xs[0] + bw + xs[1]) / 2, mid + 22, "test book", 12, 400, MUTED)
    f.arrow(xs[1] + bw + 6, mid, xs[2] - 6, mid)
    f.text((xs[1] + bw + xs[2]) / 2, mid - 30, "sign-off", 13, 700, AMBER)
    f.text((xs[1] + bw + xs[2]) / 2, mid - 12, "by a person", 12, 400, MUTED)
    f.text((xs[1] + bw + xs[2]) / 2, mid + 22, "same package", 12, 400, MUTED)
    # hotfix path: PROD -> UAT -> main
    hy = by + bh + 44
    px, ux, dx = xs[2] + bw / 2, xs[1] + bw / 2, xs[0] + bw / 2
    f.raw(f'<path d="M{px} {by + bh + 2} V{hy} H{ux + 6}" fill="none" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    f.raw(f'<path d="M{ux} {hy} V{by + bh + 5}" fill="none" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="5 4" marker-end="url(#a)"/>')
    f.raw(f'<path d="M{ux - 6} {hy} H{dx} V{by + bh + 5}" fill="none" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="5 4" marker-end="url(#a)"/>')
    f.text((px + ux) / 2, hy + 22, "hotfix: from the production tag, tested in UAT first", 12.5, 400, MUTED)
    f.text((ux + dx) / 2, hy + 22, "then brought back into main", 12.5, 400, MUTED)
    f.write()


def profiles():
    """Draw and write the figure of the kinds of profile."""
    f = Figure("profiles.svg", 132, "Profiles",
               "Five kinds of profile chosen at installation and changed later with the reprofile workflow: stack, one per slot; rigor, one; delivery, one; data patterns, per entity; domain, optional.")
    qw, qh, qg, qy = 214, 84, 16.5, 24
    items = [
        ("Stack, one per slot", "front end, back end, database,", "file storage, sign-in, reporting"),
        ("Rigor, one", "standard", "enterprise and regulated"),
        ("Delivery, one", "continuous, or progressive", "DEV, UAT, PROD with sign-off"),
        ("Data patterns, per entity", "bitemporal, append-only, outbox,", "row-level security, dynamic fields"),
        ("Domain, optional", "shared vocabulary and rules", "for a field"),
    ]
    for i, (title, a, b) in enumerate(items):
        x = 32 + i * (qw + qg)
        f.box(x, qy, qw, qh, "#E6F4EA", "#2DA44E")
        f.text(x + 12, qy + 28, title, 14, 700, anchor="start")
        f.text(x + 12, qy + 51, a, 12, 400, MUTED, "start")
        f.text(x + 12, qy + 69, b, 12, 400, MUTED, "start")
    f.write()


def status():
    """Draw and write the figure of the status page."""
    f = Figure("status.svg", 342, "Status page",
               "On the left, the files the lifecycle already writes: brief and domain, spec, decisions and contracts, plans, changes and releases, outcomes, git history. They go into status.py, which records nothing. On the right, the page it writes: waiting for you, the eight stages, criteria built and proved, plans with the task being built, releases, outcomes, changes and commits.")
    sources = [
        ("brief, domain", "Status lines, invariants"),
        ("spec", "criteria, Proved by, slices"),
        ("decisions, contracts", "what is recorded"),
        ("plans", "tasks, Progress notes"),
        ("changes, releases", "status, test results, sign-off"),
        ("outcomes", "results against the brief"),
        ("git history", "commits citing tasks and criteria"),
    ]
    sx, sw, sh, sg, sy = 32, 330, 36, 6, 40
    f.text(sx, 26, "written by the lifecycle, in the repository", 12.5, 600, MUTED, "start")
    for i, (name, what) in enumerate(sources):
        y = sy + i * (sh + sg)
        f.box(sx, y, sw, sh, "#F6F8FA", "#8C959F", rx=8)
        f.text(sx + 12, y + 23, name, 13.5, 600, anchor="start")
        f.text(sx + sw - 12, y + 23, what, 12, 400, MUTED, "end")
    mid = sy + (len(sources) * (sh + sg) - sg) / 2
    tx, tw, th = 440, 200, 84
    f.arrow(sx + sw + 8, mid, tx - 8, mid)
    f.box(tx, mid - th / 2, tw, th, "#E6EEFB", "#3B6FD4")
    f.text(tx + tw / 2, mid - 8, "status.py", 15, 600)
    f.text(tx + tw / 2, mid + 13, "reads every time,", 12.5, 400, MUTED)
    f.text(tx + tw / 2, mid + 30, "records nothing", 12.5, 400, MUTED)
    px, pw = 718, 450
    f.arrow(tx + tw + 8, mid, px - 8, mid)
    f.text(px, 26, "status.html, one page", 12.5, 600, MUTED, "start")
    f.box(px, sy, pw, len(sources) * (sh + sg) - sg, "#FFFFFF", "#8C959F")
    rows = [
        ("Waiting for you", "drafts to approve, blocked plans, open questions", True),
        ("Lifecycle", "each stage: done, in progress, not started", False),
        ("Criteria", "in a plan, built, proved; per slice and area", False),
        ("Plans", "tasks done, the task being built, last note", False),
        ("Releases", "scenarios passed and failed, sign-off", False),
        ("Outcomes", "measures met and missed, readings due", False),
        ("Changes, commits", "what is proposed, what just happened", False),
    ]
    for i, (name, what, human) in enumerate(rows):
        y = sy + 28 + i * (sh + sg)
        f.text(px + 16, y, name, 13.5, 600, AMBER if human else INK, "start")
        f.text(px + 152, y, what, 12, 400, MUTED, "start")
    f.write()


def enforcement():
    """Draw and write the figure of the layers that enforce the rules."""
    f = Figure("enforcement.svg", 250, "What is enforced, and by what",
               "Four layers a change passes, from the nearest to the agent outward: the coding tool's own settings, the check command before each commit, the full check in CI, then review and a person. Under each, what it stops. A rule with no exception is executed by one of the first three; the last judges what no tool can.")
    layers = [
        ("tool settings", "inside the agent's loop", ["edits to .lintel/", "reading secret files", "CI config without a yes", "finishing on a failing check*"], False),
        ("check", "before each commit", ["profile checks", "framework files edited", "docs that drifted", "tests weakened, undeclared"], False),
        ("check --full", "in CI, before a merge", ["all of check", "dependency audits", "other network checks", "nothing merges without it"], False),
        ("review", "fresh context, a record", ["criteria traced to tests", "mutants that survive", "security, interface", "size of the change"], False),
        ("you", "plan, merge, production", ["read the interfaces", "read the record", "read marked paths", "decide"], True),
    ]
    bw, bh, bg, bx0, by = 184, 58, 54, 34, 22
    for i, (name, when, stops, human) in enumerate(layers):
        x = bx0 + i * (bw + bg)
        f.box(x, by, bw, bh, "#FFF8E5" if human else "#E6EEFB", AMBER if human else "#3B6FD4")
        f.text(x + bw / 2, by + 25, name, 15, 600)
        f.text(x + bw / 2, by + 45, when, 12.5, 400, MUTED)
        for j, line in enumerate(stops):
            f.text(x + bw / 2, by + bh + 24 + j * 19, line, 12.5, 400, INK if not human else AMBER)
        if i < len(layers) - 1:
            f.arrow(x + bw + 4, by + bh / 2, x + bw + bg - 4, by + bh / 2)
    f.text(34, 236, "* where the coding tool can run a command when an agent stops", 12, 400, MUTED, "start")
    f.write()


FIGURES = (lifecycle, daily_loop, enforcement, staged_release, profiles, status)


def main():
    """Write every figure."""
    for figure in FIGURES:
        figure()


main()
