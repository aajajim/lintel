"""Put the screens drawn before the code on one page a person can click through.

Usage, from anywhere:
    python .lintel/tools/screens.py [project]            write screens.html, open it in a browser
    python .lintel/tools/screens.py [project] --check    only say what is wrong

The project defaults to the folder that contains `.lintel/`. It reads
`docs/screens/README.md`, whose table lists the screens, one HTML file per
screen beside it, and `docs/screens/style.css`. In a screen's file:

- `data-state="empty"` on an element shows it in that state only; several
  states may be named, separated by spaces. The states are ready, empty,
  loading and error;
- `data-go="orders"` on a link or a button leads to that screen, and
  `data-go="orders:error"` to one of its states.

The page works without a network and runs no script but its own, so a screen
is a drawing with links and never the start of the application. What the
person notes on a screen stays in their browser until they copy it.

`spec_check.py`, part of the check command, reports the same problems once
the screens are approved. Written: `screens.html`, which git should ignore.
It needs Python 3.10 or later and nothing else.

Exit codes: 0 nothing wrong; 1 at least one problem; 2 there are no screens.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the installed tools folder

from status import cited, read, section, status_of, table_rows, title_of  # noqa: E402

STATES = ("ready", "empty", "loading", "error")
OUTSIDE = re.compile(r"(?i)^\s*(?:[a-z][a-z0-9+.-]*:)?//")

INSIDE = """
(function () {
  var state = document.body.getAttribute('data-show');
  document.querySelectorAll('[data-state]').forEach(function (e) {
    if (e.getAttribute('data-state').split(/\\s+/).indexOf(state) < 0) { e.remove(); }
  });
  document.addEventListener('submit', function (event) { event.preventDefault(); });
  document.addEventListener('click', function (event) {
    var to = event.target.closest('[data-go]');
    if (event.target.closest('a')) { event.preventDefault(); }
    if (to) { event.preventDefault(); parent.postMessage({ go: to.getAttribute('data-go') }, '*'); }
  });
})();
"""

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Screens: __TITLE__</title>
<style>
:root{--ink:#1f2328;--muted:#57606a;--line:#d0d7de;--bg:#eef1f4;--card:#fff;--on:#1f6feb}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;height:100vh;display:grid;grid-template:auto 1fr/250px 1fr 290px;font:15px/1.45 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg)}
header{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center;padding:10px 16px;background:var(--card);border-bottom:1px solid var(--line)}
h1{font-size:17px;margin:0 auto 0 0}h2{font-size:13px;margin:0 0 6px;color:var(--muted)}
button{font:inherit;color:inherit;cursor:pointer;border:1px solid var(--line);background:var(--card);border-radius:6px;padding:4px 12px}
button[aria-pressed=true],button[aria-current=true]{background:var(--on);border-color:var(--on);color:#fff}
button:focus-visible,textarea:focus-visible{outline:3px solid #0969da;outline-offset:2px}
.group{display:flex;gap:4px;align-items:center}.group span{color:var(--muted);font-size:13px;margin-right:4px}
nav,aside{background:var(--card);padding:14px;overflow:auto}nav{border-right:1px solid var(--line)}aside{border-left:1px solid var(--line)}
nav button{display:block;width:100%;text-align:left;margin-bottom:6px}
main{overflow:hidden;padding:16px;min-width:0;min-height:0}
iframe{border:1px solid var(--line);background:#fff;max-width:none;display:block;transform-origin:0 0}
textarea{width:100%;min-height:150px;font:inherit;padding:8px;border:1px solid var(--line);border-radius:6px;resize:vertical}
aside p{margin:0 0 14px}.muted{color:var(--muted);font-size:13px}#out{margin-top:10px}
@media (max-width:900px){body{height:auto;grid-template:none/1fr}nav,aside{border:0}main{height:75vh}}
</style></head><body>
<header><h1>__TITLE__</h1>
<div class="group" id="states" role="group" aria-label="State"><span>State</span></div>
<div class="group" id="widths" role="group" aria-label="Width"><span>Width</span></div></header>
<nav aria-label="Screens"><h2>Screens</h2><div id="list"></div></nav>
<main><iframe id="view" title="Screen" sandbox="allow-scripts allow-forms"></iframe></main>
<aside><h2>Shows</h2><p id="criteria"></p>
<h2><label for="note">What should change here</label></h2><textarea id="note"></textarea>
<p class="muted" id="kept">Kept in this browser as you type.</p>
<button id="copy" type="button">Copy all my notes</button><textarea id="out" readonly hidden aria-label="All notes"></textarea>
<p class="muted">Paste them to your agent. A drawing: nothing is saved, and the real components may differ in detail.</p></aside>
<script id="data" type="application/json">__DATA__</script>
<script>
(function () {
  var d = JSON.parse(document.getElementById('data').textContent), byId = {}, at = '', state = 'ready', width = 1280, notes = {};
  var key = 'screens:' + d.project, view = document.getElementById('view'), note = document.getElementById('note');
  d.screens.forEach(function (s) { byId[s.id] = s; });
  try { notes = JSON.parse(localStorage.getItem(key)) || {}; } catch (e) {}
  function button(text, into, act) { var b = document.createElement('button'); b.type = 'button'; b.textContent = text; b.onclick = act; into.appendChild(b); return b; }
  function show(id, wanted) {
    var s = byId[id]; if (!s) { return; }
    at = id; state = s.states.indexOf(wanted) < 0 ? s.states[0] : wanted;
    view.srcdoc = d.before + state + d.middle + s.body + d.after;
    view.title = s.name + ', ' + state;
    document.getElementById('criteria').textContent = s.criteria || 'No criterion named.';
    note.value = notes[id] || '';
    draw();
  }
  function draw() {
    list.forEach(function (b, i) { b.setAttribute('aria-current', String(d.screens[i].id === at)); b.textContent = d.screens[i].name + (notes[d.screens[i].id] ? ' \u270e' : ''); });
    states.forEach(function (b, i) { b.hidden = byId[at].states.indexOf(d.states[i]) < 0; b.setAttribute('aria-pressed', String(d.states[i] === state)); });
    widths.forEach(function (b, i) { b.setAttribute('aria-pressed', String(sizes[i][1] === width)); });
    fit();
  }
  function fit() {
    var room = document.querySelector('main'), wide = room.clientWidth - 32, scale = Math.min(1, wide / width);
    view.style.width = width + 'px'; view.style.height = (room.clientHeight - 32) / scale + 'px';
    view.style.transform = 'scale(' + scale + ')'; view.style.marginLeft = Math.max(0, (wide - width) / 2) + 'px';
  }
  var sizes = [['Phone', 390], ['Tablet', 820], ['Desktop', 1280]];
  var list = d.screens.map(function (s) { return button(s.name, document.getElementById('list'), function () { show(s.id, 'ready'); }); });
  var states = d.states.map(function (s) { return button(s, document.getElementById('states'), function () { show(at, s); }); });
  var widths = sizes.map(function (s) { return button(s[0], document.getElementById('widths'), function () { width = s[1]; draw(); }); });
  note.oninput = function () {
    notes[at] = note.value;
    try { localStorage.setItem(key, JSON.stringify(notes)); } catch (e) { document.getElementById('kept').textContent = 'This browser cannot keep them: copy them before you close the page.'; }
    draw();
  };
  document.getElementById('copy').onclick = function () {
    var out = document.getElementById('out');
    out.value = d.screens.filter(function (s) { return (notes[s.id] || '').trim(); }).map(function (s) { return s.name + ' (' + s.file + '): ' + notes[s.id].trim(); }).join('\n\n') || 'No notes.';
    out.hidden = false; out.select();
    try { document.execCommand('copy'); } catch (e) {}
  };
  window.addEventListener('resize', fit);
  window.addEventListener('message', function (event) {
    if (event.source !== view.contentWindow || !event.data || typeof event.data.go !== 'string') { return; }
    var to = event.data.go.split(':'); show(to[0], to[1] || 'ready');
  });
  show(d.screens[0].id, 'ready');
})();
</script></body></html>
"""


class ScreensError(Exception):
    """There are no screens to show; reported in one line."""


class _Reader(HTMLParser):
    """Collect what a screen's file uses.

    Attributes:
        states: The states named by `data-state`.
        links: The targets named by `data-go`.
        problems: What a drawing may not hold, one message each.
    """

    def __init__(self) -> None:
        super().__init__()
        self.states: set[str] = set()
        self.links: list[str] = []
        self.problems: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Look at one element."""
        line = self.getpos()[0]
        if tag in ("script", "iframe", "object", "embed", "link", "html", "body"):
            self.problems.append(f"line {line}: <{tag}> does not belong in a drawing")
        for name, value in attrs:
            value = value or ""
            if name == "data-state":
                self.states |= set(value.split())
            elif name == "data-go":
                self.links.append(value)
            elif name.startswith("on"):
                self.problems.append(f"line {line}: `{name}` runs a script; use data-go or data-state")
            elif name in ("src", "href", "srcset", "action") and OUTSIDE.match(value):
                self.problems.append(f"line {line}: {value} needs the network")


def screen_list(project: Path) -> list[dict]:
    """Read the table of screens and the file of each.

    Args:
        project: The project's root folder.

    Returns:
        One entry per row, in order: `id` (the file's name without `.html`), `name`, `file`, `criteria`
        and `left_out` as written, the `body` ('' when the file is missing), and what the file uses:
        `states`, `links` and `problems`.
    """
    found = []
    for cells in table_rows(section(read(project / "docs/screens/README.md"), "Screens")):
        if len(cells) < 3 or "<" in cells[1] or not cells[1]:
            continue
        file = cells[1].strip("` ")
        inside = Path(file).name == file and file.endswith(".html")
        body = read(project / "docs/screens" / file) if inside else ""
        reader = _Reader()
        reader.feed(body)
        found.append({"id": Path(file).stem, "name": cells[0], "file": file, "criteria": cells[2], "body": body,
                      "left_out": cells[3] if len(cells) > 3 else "", "states": reader.states,
                      "links": reader.links, "problems": reader.problems})
    return found


def problems(project: Path, defined: set[str] | None = None) -> list[str]:
    """Say what is wrong with the screens.

    Args:
        project: The project's root folder.
        defined: The criteria the spec defines; None to leave them unchecked.

    Returns:
        One message per problem, each starting with the file it concerns.
    """
    folder, found = project / "docs/screens", []
    screens = screen_list(project)
    index = "docs/screens/README.md"
    if not screens:
        return [f"{index}: its table lists no screen"]
    names = [s["file"] for s in screens]
    found += [f"{index}: lists {name} twice" for name in sorted({n for n in names if names.count(n) > 1})]
    found += [f"docs/screens/{p.name}: not in the table of {index}" for p in sorted(folder.glob("*.html")) if p.name not in names]
    known = {s["id"]: s for s in screens}
    for screen in screens:
        where = f"docs/screens/{screen['file']}"
        if not screen["body"].strip():
            found.append(f"{index}: {screen['file']} is missing, empty, or not an .html file in docs/screens/")
            continue
        found += [f"{where}: {p}" for p in screen["problems"]]
        found += [f"{where}: `{s}` is not a state; they are {', '.join(STATES)}" for s in sorted(screen["states"] - set(STATES))]
        for state in STATES[1:]:
            if state not in screen["states"] and state not in screen["left_out"].lower():
                found.append(f"{where}: no {state} state; draw it, or say why not under `States left out`")
        for link in screen["links"]:
            to, _, state = link.partition(":")
            if to not in known:
                found.append(f"{where}: data-go leads to `{to}`, which is no screen")
            elif state and state != "ready" and state not in known[to]["states"]:
                found.append(f"{where}: data-go leads to the state `{state}` of `{to}`, which is not drawn")
        if defined is not None:
            found += [f"{index}: {screen['name']} cites {i}, which the spec does not define" for i in sorted(cited(screen["criteria"]) - defined)]
    style = read(folder / "style.css")
    if not style.strip():
        found.append("docs/screens/style.css: missing or empty")
    for match in re.finditer(r"(?i)@import|url\(\s*['\"]?(?!data:|#)[^)]*\)|</style", style):
        found.append(f"docs/screens/style.css:{style.count(chr(10), 0, match.start()) + 1}: {match.group()[:60]} reaches outside the page")
    return found


def page(project: Path) -> str:
    """Build the page that shows every screen.

    Args:
        project: The project's root folder.

    Returns:
        A complete HTML document that needs no other file and no network.

    Raises:
        ScreensError: No screen is listed.
    """
    screens = screen_list(project)
    if not screens:
        raise ScreensError(f"{project}/docs/screens/README.md lists no screen; the screens workflow writes it")
    title = title_of(read(project / "docs/brief.md"), project.name)
    policy = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:; script-src 'unsafe-inline'"
    style = re.sub(r"(?i)</style", "", read(project / "docs/screens/style.css"))
    data = {
        "project": f"{project.name}:{title}", "states": STATES,
        "before": f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="{policy}">'
                  f'<meta name="viewport" content="width=device-width,initial-scale=1"><style>{style}</style></head><body data-show="',
        "middle": '">', "after": f"<script>{INSIDE}</script></body></html>",
        "screens": [{"id": s["id"], "name": s["name"], "file": s["file"], "criteria": s["criteria"], "body": s["body"],
                     "states": [state for state in STATES if state == "ready" or state in s["states"]]} for s in screens],
    }
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return PAGE.replace("__TITLE__", html.escape(title)).replace("__DATA__", payload)


def main(argv: list[str] | None = None) -> int:
    """Run the tool from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 nothing wrong, 1 at least one problem, 2 there are no screens.
    """
    parser = argparse.ArgumentParser(description="Show the screens drawn before the code.")
    parser.add_argument("project", type=Path, nargs="?", default=Path(__file__).resolve().parents[2])
    parser.add_argument("--check", action="store_true", help="only say what is wrong; write nothing")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    try:
        text = page(project)
    except ScreensError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not args.check:
        (project / "screens.html").write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {project / 'screens.html'}: open it in a browser")
    found = problems(project)
    for problem in found:
        print(f"  {problem}")
    print(f"{len(found)} problem(s)." if found else f"{len(screen_list(project))} screen(s), status: {status_of(read(project / 'docs/screens/README.md')) or 'draft'}.")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
