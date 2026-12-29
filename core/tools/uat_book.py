"""Generate the page on which people try a release, or what one plan built.

Usage:
    python .lintel/tools/uat_book.py <folder> [--only S-03,S-07] [--round 2]

The folder is a release's (`docs/releases/<version>`) or a plan's
(`docs/trials/<plan>`). Reads <folder>/scenarios.json and writes
<folder>/uat-test-book.html (or uat-test-book-round-N.html), a single
file that testers open in a browser. They mark each scenario, comment, attach
screenshots, and export one results file to send back.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

STATUSES = ("pass", "fail", "blocked")

LABELS = {
    "en": {
        "tester": "Your name", "progress": "{done} of {total} scenarios answered",
        "export": "Export my results", "criteria": "Covers", "role": "Sign in as",
        "preconditions": "Before you start", "steps": "Steps", "expected": "Expected result",
        "pass": "Works", "fail": "Does not work", "blocked": "Could not test",
        "comment": "Comment", "commentHint": "What happened, and what you expected instead",
        "screenshots": "Screenshots", "addScreenshot": "Add a screenshot",
        "pasteHint": "or paste one with Ctrl+V after clicking in this scenario",
        "remove": "Remove", "needName": "Enter your name before exporting.",
        "needComment": "Add a comment to each scenario marked as not working or not testable.",
        "unanswered": "{n} scenario(s) have no answer yet. Export anyway?",
        "notSaved": "Your answers could not be saved in this browser. Export them before closing the page.",
        "saved": "Answers are saved in this browser as you go.",
        "exported": "Results file downloaded. Send it back as described in the instructions.",
        "environment": "Environment", "round": "Round", "instructions": "How to answer", "notTried": "Not in this book",
        "instructionsText": "For each scenario, follow the steps, then choose one answer. If it does not work, describe what happened and add a screenshot if it helps. When you have finished, enter your name and export your results: a file is downloaded, which you send back.",
    },
    "fr": {
        "tester": "Votre nom", "progress": "{done} scénario(s) traité(s) sur {total}",
        "export": "Exporter mes résultats", "criteria": "Couvre", "role": "Se connecter en tant que",
        "preconditions": "Avant de commencer", "steps": "Étapes", "expected": "Résultat attendu",
        "pass": "Fonctionne", "fail": "Ne fonctionne pas", "blocked": "Test impossible",
        "comment": "Commentaire", "commentHint": "Ce qui s'est passé, et ce que vous attendiez",
        "screenshots": "Captures d'écran", "addScreenshot": "Ajouter une capture",
        "pasteHint": "ou collez-la avec Ctrl+V après avoir cliqué dans ce scénario",
        "remove": "Retirer", "needName": "Saisissez votre nom avant d'exporter.",
        "needComment": "Ajoutez un commentaire à chaque scénario marqué comme ne fonctionnant pas ou impossible à tester.",
        "unanswered": "{n} scénario(s) sans réponse. Exporter quand même ?",
        "notSaved": "Vos réponses n'ont pas pu être enregistrées dans ce navigateur. Exportez-les avant de fermer la page.",
        "saved": "Vos réponses sont enregistrées dans ce navigateur au fur et à mesure.",
        "exported": "Fichier de résultats téléchargé. Renvoyez-le comme indiqué dans les consignes.",
        "environment": "Environnement", "round": "Tour", "instructions": "Comment répondre", "notTried": "Absent de ce cahier",
        "instructionsText": "Pour chaque scénario, suivez les étapes puis choisissez une réponse. Si cela ne fonctionne pas, décrivez ce qui s'est passé et ajoutez une capture d'écran si elle aide à comprendre. Quand vous avez terminé, saisissez votre nom et exportez vos résultats : un fichier est téléchargé, que vous renvoyez.",
    },
}

PAGE = r"""<!DOCTYPE html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root { --ink:#1f2328; --muted:#57606a; --line:#d0d7de; --bg:#f6f8fa; --pass:#1a7f37; --fail:#cf222e; --blocked:#9a6700; }
* { box-sizing: border-box; }
body { margin:0; font:16px/1.5 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color:var(--ink); background:var(--bg); }
header { position:sticky; top:0; z-index:2; background:#fff; border-bottom:1px solid var(--line); padding:12px 20px; }
header h1 { margin:0 0 2px; font-size:20px; }
.meta { color:var(--muted); font-size:14px; }
.bar { display:flex; flex-wrap:wrap; gap:12px; align-items:center; margin-top:10px; }
.bar input { font:inherit; padding:6px 10px; border:1px solid var(--line); border-radius:6px; min-width:220px; }
button { font:inherit; cursor:pointer; border:1px solid var(--line); background:#fff; border-radius:6px; padding:6px 14px; }
button.primary { background:#1f6feb; border-color:#1f6feb; color:#fff; font-weight:600; }
#note { font-size:14px; color:var(--muted); }
#note.warn { color:var(--fail); font-weight:600; }
main { max-width:900px; margin:0 auto; padding:20px; }
.help { background:#fff; border:1px solid var(--line); border-radius:8px; padding:12px 16px; margin-bottom:16px; font-size:15px; }
.help strong { display:block; margin-bottom:4px; } .help ul { margin:0; padding-left:22px; }
.card { background:#fff; border:1px solid var(--line); border-left:6px solid var(--line); border-radius:8px; padding:16px 18px; margin-bottom:16px; }
.card.pass { border-left-color:var(--pass); } .card.fail { border-left-color:var(--fail); } .card.blocked { border-left-color:var(--blocked); }
.card.missing { outline:2px solid var(--fail); }
.card h2 { margin:0 0 6px; font-size:17px; }
.card h2 span { color:var(--muted); font-weight:400; margin-right:8px; }
dl { margin:8px 0; } dt { font-weight:600; font-size:14px; color:var(--muted); margin-top:8px; } dd { margin:0; white-space:pre-wrap; }
ol { margin:0; padding-left:22px; }
.answers { display:flex; flex-wrap:wrap; gap:8px; margin:14px 0 10px; }
.answers button[aria-pressed="true"] { color:#fff; font-weight:600; }
.answers button.pass[aria-pressed="true"] { background:var(--pass); border-color:var(--pass); }
.answers button.fail[aria-pressed="true"] { background:var(--fail); border-color:var(--fail); }
.answers button.blocked[aria-pressed="true"] { background:var(--blocked); border-color:var(--blocked); }
label { display:block; font-weight:600; font-size:14px; margin-top:8px; }
textarea { width:100%; min-height:70px; font:inherit; padding:8px 10px; border:1px solid var(--line); border-radius:6px; resize:vertical; }
.shots { display:flex; flex-wrap:wrap; gap:10px; margin-top:8px; }
.shot { border:1px solid var(--line); border-radius:6px; padding:6px; text-align:center; font-size:13px; }
.shot img { display:block; max-width:180px; max-height:120px; margin-bottom:4px; }
.hint { color:var(--muted); font-size:13px; margin-left:8px; }
@media print { header { position:static; } button, .hint, input[type=file] { display:none; } }
</style>
</head>
<body>
<header>
  <h1 id="title"></h1>
  <div class="meta" id="meta"></div>
  <div class="bar">
    <input id="tester" type="text" autocomplete="name">
    <button id="export" class="primary" type="button"></button>
    <span id="progress"></span>
    <span id="note" role="status"></span>
  </div>
</header>
<main>
  <div class="help"><strong id="helpTitle"></strong><span id="helpText"></span></div>
  <div class="help" id="notTried" hidden><strong></strong><ul></ul></div>
  <div id="list"></div>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
(function () {
  var book = JSON.parse(document.getElementById('data').textContent);
  var L = book.labels;
  var key = 'uat:' + book.release + ':' + book.round;
  var state = { tester: '', results: {} };
  var active = null;
  try { var raw = localStorage.getItem(key); if (raw) { state = JSON.parse(raw); } } catch (e) {}
  if (!state.results) { state.results = {}; }

  function el(tag, text, cls) { var n = document.createElement(tag); if (text) { n.textContent = text; } if (cls) { n.className = cls; } return n; }
  function result(id) { if (!state.results[id]) { state.results[id] = { status: 'not-run', comment: '', screenshots: [] }; } return state.results[id]; }
  function note(text, warn) { var n = document.getElementById('note'); n.textContent = text; n.className = warn ? 'warn' : ''; }
  function save() { try { localStorage.setItem(key, JSON.stringify(state)); note(L.saved, false); } catch (e) { note(L.notSaved, true); } progress(); }
  function progress() {
    var done = book.scenarios.filter(function (s) { return result(s.id).status !== 'not-run'; }).length;
    document.getElementById('progress').textContent = L.progress.replace('{done}', done).replace('{total}', book.scenarios.length);
  }

  function addImage(id, file, redraw) {
    if (!file || file.type.indexOf('image/') !== 0) { return; }
    var reader = new FileReader();
    reader.onload = function () {
      var img = new Image();
      img.onload = function () {
        var max = 1600, scale = Math.min(1, max / img.width);
        var canvas = document.createElement('canvas');
        canvas.width = Math.round(img.width * scale); canvas.height = Math.round(img.height * scale);
        canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
        result(id).screenshots.push({ name: file.name || 'screenshot', data: canvas.toDataURL('image/jpeg', 0.82) });
        save(); redraw();
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  }

  function card(s) {
    var r = result(s.id);
    var box = el('section', null, 'card');
    box.id = 'card-' + s.id;
    box.tabIndex = -1;
    var h = el('h2'); h.appendChild(el('span', s.id)); h.appendChild(document.createTextNode(s.title)); box.appendChild(h);
    var dl = el('dl');
    function row(label, value) { if (value) { dl.appendChild(el('dt', label)); dl.appendChild(el('dd', value)); } }
    row(L.criteria, (s.criteria || []).join(', '));
    row(L.role, s.role);
    row(L.preconditions, s.preconditions);
    dl.appendChild(el('dt', L.steps));
    var dd = el('dd'), ol = el('ol');
    (s.steps || []).forEach(function (step) { ol.appendChild(el('li', step)); });
    dd.appendChild(ol); dl.appendChild(dd);
    row(L.expected, s.expected);
    box.appendChild(dl);

    var answers = el('div', null, 'answers');
    ['pass', 'fail', 'blocked'].forEach(function (status) {
      var b = el('button', L[status], status); b.type = 'button';
      b.addEventListener('click', function () { r.status = (r.status === status) ? 'not-run' : status; save(); paint(); });
      answers.appendChild(b);
    });
    box.appendChild(answers);

    var lab = el('label', L.comment); lab.htmlFor = 'comment-' + s.id; box.appendChild(lab);
    var ta = el('textarea'); ta.id = 'comment-' + s.id; ta.placeholder = L.commentHint; ta.value = r.comment;
    ta.addEventListener('input', function () { r.comment = ta.value; save(); box.classList.remove('missing'); });
    box.appendChild(ta);

    box.appendChild(el('label', L.screenshots));
    var pick = el('button', L.addScreenshot); pick.type = 'button';
    var file = el('input'); file.type = 'file'; file.accept = 'image/*'; file.multiple = true; file.hidden = true;
    pick.addEventListener('click', function () { file.click(); });
    file.addEventListener('change', function () { Array.prototype.forEach.call(file.files, function (f) { addImage(s.id, f, shotsDraw); }); file.value = ''; });
    box.appendChild(pick); box.appendChild(file); box.appendChild(el('span', L.pasteHint, 'hint'));
    var shots = el('div', null, 'shots'); box.appendChild(shots);
    function shotsDraw() {
      shots.textContent = '';
      r.screenshots.forEach(function (shot, i) {
        var d = el('div', null, 'shot'); var im = el('img'); im.src = shot.data; im.alt = shot.name; d.appendChild(im);
        var rm = el('button', L.remove); rm.type = 'button';
        rm.addEventListener('click', function () { r.screenshots.splice(i, 1); save(); shotsDraw(); });
        d.appendChild(rm); shots.appendChild(d);
      });
    }
    function paint() {
      box.classList.remove('pass', 'fail', 'blocked');
      if (r.status !== 'not-run') { box.classList.add(r.status); }
      Array.prototype.forEach.call(answers.children, function (b) { b.setAttribute('aria-pressed', String(b.classList.contains(r.status))); });
    }
    box.addEventListener('focusin', function () { active = { id: s.id, redraw: shotsDraw }; });
    box.addEventListener('click', function () { active = { id: s.id, redraw: shotsDraw }; });
    paint(); shotsDraw();
    return box;
  }

  document.addEventListener('paste', function (event) {
    if (!active || !event.clipboardData) { return; }
    Array.prototype.forEach.call(event.clipboardData.items, function (item) {
      if (item.kind === 'file' && item.type.indexOf('image/') === 0) { event.preventDefault(); addImage(active.id, item.getAsFile(), active.redraw); }
    });
  });

  document.getElementById('title').textContent = book.title;
  var meta = [book.release, L.environment + ': ' + book.environment];
  if (book.url) { meta.push(book.url); }
  if (book.round > 1) { meta.push(L.round + ' ' + book.round); }
  document.getElementById('meta').textContent = meta.join('  ·  ');
  document.getElementById('helpTitle').textContent = L.instructions;
  document.getElementById('helpText').textContent = book.instructions || L.instructionsText;
  var left = document.getElementById('notTried'), skipped = Object.keys(book.not_tried);
  left.hidden = !skipped.length;
  left.querySelector('strong').textContent = L.notTried;
  skipped.forEach(function (id) { left.querySelector('ul').appendChild(el('li', id + ': ' + book.not_tried[id])); });
  var tester = document.getElementById('tester');
  tester.placeholder = L.tester; tester.setAttribute('aria-label', L.tester); tester.value = state.tester || '';
  tester.addEventListener('input', function () { state.tester = tester.value; save(); });
  var list = document.getElementById('list');
  book.scenarios.forEach(function (s) { list.appendChild(card(s)); });
  progress();

  var exportButton = document.getElementById('export');
  exportButton.textContent = L.export;
  exportButton.addEventListener('click', function () {
    if (!state.tester || !state.tester.trim()) { note(L.needName, true); tester.focus(); return; }
    var missing = book.scenarios.filter(function (s) { var r = result(s.id); return (r.status === 'fail' || r.status === 'blocked') && !r.comment.trim(); });
    if (missing.length) {
      note(L.needComment, true);
      missing.forEach(function (s) { document.getElementById('card-' + s.id).classList.add('missing'); });
      document.getElementById('card-' + missing[0].id).scrollIntoView({ block: 'center' });
      return;
    }
    var open = book.scenarios.filter(function (s) { return result(s.id).status === 'not-run'; }).length;
    if (open && !window.confirm(L.unanswered.replace('{n}', open))) { return; }
    var out = {
      release: book.release, round: book.round, tester: state.tester.trim(), exported: new Date().toISOString(),
      results: book.scenarios.map(function (s) { var r = result(s.id); return { id: s.id, status: r.status, comment: r.comment, screenshots: r.screenshots }; })
    };
    var slug = state.tester.trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'tester';
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], { type: 'application/json' }));
    a.download = 'uat-results-' + book.release + '-round-' + book.round + '-' + slug + '.json';
    document.body.appendChild(a); a.click(); a.remove();
    note(L.exported, false);
  });
})();
</script>
</body>
</html>
"""


class BookError(Exception):
    """A problem in the scenarios file."""


def load_scenarios(folder: Path) -> dict:
    """Read and validate <folder>/scenarios.json.

    Args:
        folder: The folder of the release or of the plan.

    Returns:
        The content of the file.

    Raises:
        BookError: The file is missing, is not valid JSON, lacks a required key, or uses a
            scenario id twice, or `not_tried` is not a criterion-to-reason object.
    """
    path = folder / "scenarios.json"
    if not path.is_file():
        raise BookError(f"{path} not found")
    try:
        book = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BookError(f"{path}: invalid JSON ({exc})") from exc
    for key in ("release", "title", "scenarios"):
        if not book.get(key):
            raise BookError(f"{path}: '{key}' is required")
    skipped = book.get("not_tried", {})
    if not isinstance(skipped, dict) or not all(isinstance(why, str) and why.strip() for why in skipped.values()):
        raise BookError(f"{path}: 'not_tried' must give a reason for each criterion")
    seen: set[str] = set()
    for n, scenario in enumerate(book["scenarios"], 1):
        for key in ("id", "title", "steps", "expected"):
            if not scenario.get(key):
                raise BookError(f"{path}: scenario {n} has no '{key}'")
        if scenario["id"] in seen:
            raise BookError(f"{path}: scenario id {scenario['id']} is used twice")
        seen.add(scenario["id"])
        if not isinstance(scenario["steps"], list):
            raise BookError(f"{path}: scenario {scenario['id']}: 'steps' must be a list")
    return book


def build(folder: Path, only: list[str], round_number: int) -> Path:
    """Write the test book and return its path.

    Args:
        folder: The folder of the release or of the plan, holding `scenarios.json`.
        only: Scenario ids to include; empty for all.
        round_number: The acceptance round, shown in the book and in its file name.

    Returns:
        The path of the HTML file written.

    Raises:
        BookError: The scenarios file is invalid, its language is not supported, or an id in
            `only` is unknown.
    """
    book = load_scenarios(folder)
    language = book.get("language", "en")
    if language not in LABELS:
        raise BookError(f"language must be one of {', '.join(LABELS)}")
    if only:
        known = {s["id"] for s in book["scenarios"]}
        unknown = [i for i in only if i not in known]
        if unknown:
            raise BookError(f"unknown scenario id(s): {', '.join(unknown)}")
        book["scenarios"] = [s for s in book["scenarios"] if s["id"] in only]
    data = {
        "release": str(book["release"]),
        "title": book["title"],
        "environment": book.get("environment", "UAT"),
        "url": book.get("url", ""),
        "instructions": book.get("instructions", ""),
        "round": round_number,
        "not_tried": book.get("not_tried", {}),
        "labels": LABELS[language],
        "scenarios": book["scenarios"],
    }
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    title = book["title"].replace("&", "&amp;").replace("<", "&lt;")
    page = PAGE.replace("__LANG__", language).replace("__TITLE__", title).replace("__DATA__", payload)
    name = "uat-test-book.html" if round_number == 1 else f"uat-test-book-round-{round_number}.html"
    out = folder / name
    out.write_text(page, encoding="utf-8", newline="\n")
    return out


def main(argv: list[str] | None = None) -> int:
    """Run the test book builder from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 written, 2 the scenarios file is invalid.
    """
    parser = argparse.ArgumentParser(description="Generate the page on which people try what was built.")
    parser.add_argument("folder", type=Path, help="folder containing scenarios.json")
    parser.add_argument("--only", default="", help="comma-separated scenario ids, for a retest round")
    parser.add_argument("--round", type=int, default=1, dest="round_number", help="test round number (default 1)")
    args = parser.parse_args(argv)
    only = [i.strip() for i in args.only.split(",") if i.strip()]
    try:
        out = build(args.folder, only, args.round_number)
    except BookError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
