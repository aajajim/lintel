"""Check that Python code can be used without opening it: every public name documented in full.

Usage:
    python .lintel/tools/py_docs.py <file or folder>... [--private]

For every module, public class and public function or method under the
given paths (test files left out) it reports:

- no docstring;
- a parameter that the docstring's `Args:` section does not describe;
- a value returned (or yielded) with no `Returns:` (or `Yields:`) section;
- an exception raised in the body that the `Raises:` section does not name;
- a class with annotated attributes (a dataclass, a protocol, a schema)
  that its `Attributes:` section does not describe.

Docstrings follow the Google style: sections `Args:`, `Returns:`,
`Yields:`, `Raises:`, `Attributes:`, each item on its own line as
`name: what it is`. Constructor parameters may be described in the class
docstring or in `__init__`.

Not checked, because nothing is asked of them: names starting with an
underscore (unless `--private`), nested functions, properties (described
as attributes), `@overload` and `@override` definitions, and other dunder
methods.

It needs Python 3.10 or later and nothing else. It changes nothing.

Exit codes: 0 everything documented; 1 at least one gap; 2 no path given.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

SKIPPED_DECORATORS = {"overload", "override", "property", "cached_property", "setter", "getter", "deleter"}
SECTION = r"(?m)^\s*{name}:\s*$"


def decorator_names(node: ast.AST) -> set[str]:
    """Give the bare names of a definition's decorators.

    Args:
        node: A class or function definition.

    Returns:
        The last part of each decorator's name, without arguments.
    """
    names = set()
    for dec in getattr(node, "decorator_list", []):
        target = dec.func if isinstance(dec, ast.Call) else dec
        names.add(target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", ""))
    return names


def section_body(doc: str, *names: str) -> str | None:
    """Find a section of a Google-style docstring.

    Args:
        doc: The docstring.
        *names: Accepted section titles, without the colon; the first present wins.

    Returns:
        The section's text up to the next section, or None when none is present.
    """
    for name in names:
        match = re.search(SECTION.format(name=name), doc)
        if match:
            rest = doc[match.end():]
            end = re.search(r"(?m)^\s*[A-Z][A-Za-z ]+:\s*$", rest)
            return rest[:end.start()] if end else rest
    return None


def described(body: str | None, name: str) -> bool:
    """Say whether a section has an item for a name.

    Args:
        body: A section's text, or None when the section is absent.
        name: The parameter, attribute or exception to look for.

    Returns:
        True when an indented line starts with the name and carries a colon.
    """
    return body is not None and re.search(rf"(?m)^\s+\*{{0,2}}{re.escape(name)}\b[^\n]*:", body) is not None


def own_nodes(function: ast.AST):
    """Walk a function's own body.

    Args:
        function: The function definition.

    Yields:
        Each node of the body, without entering nested functions, lambdas or classes.
    """
    stack = list(ast.iter_child_nodes(function))
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        yield node
        stack.extend(ast.iter_child_nodes(node))


def parameters(function: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    """List the parameters a caller supplies.

    Args:
        function: The function definition.

    Returns:
        Every parameter name in order, `*args` and `**kwargs` included, `self` and `cls` left out.
    """
    args = function.args
    names = [a.arg for a in args.posonlyargs + args.args + args.kwonlyargs]
    names += [a.arg for a in (args.vararg, args.kwarg) if a]
    return [n for n in names if n not in ("self", "cls")]


def check_function(function, doc: str, extra_args: str | None = None) -> list[str]:
    """Compare what a function does with what its docstring says.

    Args:
        function: The function definition.
        doc: Its docstring, not empty.
        extra_args: The `Args:` section of the owning class, for a constructor.

    Returns:
        One sentence per gap: a parameter, return value, yield or exception left undescribed.
    """
    gaps = []
    args = section_body(doc, "Args", "Arguments", "Parameters")
    for name in parameters(function):
        if not described(args, name) and not described(extra_args, name):
            gaps.append(f"parameter `{name}` not described under Args:")
    nodes = list(own_nodes(function))
    if any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in nodes):
        if section_body(doc, "Yields") is None:
            gaps.append("yields a value but has no Yields: section")
    elif any(isinstance(n, ast.Return) and n.value is not None
             and not (isinstance(n.value, ast.Constant) and n.value.value is None) for n in nodes):
        if function.name != "__init__" and section_body(doc, "Returns") is None:
            gaps.append("returns a value but has no Returns: section")
    raises = section_body(doc, "Raises")
    for node in nodes:
        if isinstance(node, ast.Raise) and node.exc is not None:
            target = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
            name = target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", "")
            if name and name[0].isupper() and name != "NotImplementedError" and not described(raises, name):
                gap = f"raises `{name}`, not named under Raises:"
                if gap not in gaps:
                    gaps.append(gap)
    return gaps


def check_file(path: Path, private: bool) -> list[str]:
    """Check one Python file.

    Args:
        path: The file to read.
        private: Whether names starting with an underscore are checked too.

    Returns:
        One line per gap, as `path:line: name: what is missing`; a single line when the file cannot be parsed.
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError) as exc:
        return [f"{path}: cannot be read as Python ({exc})"]
    problems = []
    if tree.body and ast.get_docstring(tree) is None:
        problems.append(f"{path}:1: module: no docstring saying what it is for")

    def wanted(name: str) -> bool:
        return private or not name.startswith("_")

    def visit(body: list[ast.stmt], owner: ast.ClassDef | None) -> None:
        for node in body:
            if isinstance(node, ast.ClassDef) and wanted(node.name):
                doc = ast.get_docstring(node) or ""
                where = f"{path}:{node.lineno}: class {node.name}"
                if not doc:
                    problems.append(f"{where}: no docstring")
                is_enum = any(getattr(b, "id", getattr(b, "attr", "")).endswith("Enum") for b in node.bases)
                fields = [s.target.id for s in node.body if isinstance(s, ast.AnnAssign)
                          and isinstance(s.target, ast.Name) and wanted(s.target.id)]
                if doc and fields and not is_enum:
                    attributes = section_body(doc, "Attributes")
                    for name in fields:
                        if not described(attributes, name) and not described(section_body(doc, "Args"), name):
                            problems.append(f"{where}: attribute `{name}` not described under Attributes:")
                visit(node.body, node)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                dunder = node.name.startswith("__") and node.name.endswith("__")
                if decorator_names(node) & SKIPPED_DECORATORS:
                    continue
                if dunder and node.name not in ("__init__", "__call__"):
                    continue
                if not dunder and not wanted(node.name):
                    continue
                doc = ast.get_docstring(node) or ""
                label = f"{owner.name}.{node.name}" if owner else node.name
                where = f"{path}:{node.lineno}: {label}"
                class_args = section_body(ast.get_docstring(owner) or "", "Args") if owner else None
                if not doc:
                    if node.name == "__init__" and all(described(class_args, p) for p in parameters(node)):
                        continue  # the class docstring documents the constructor
                    problems.append(f"{where}: no docstring")
                    continue
                extra = class_args if node.name == "__init__" else None
                problems.extend(f"{where}: {gap}" for gap in check_function(node, doc, extra))

    visit(tree.body, None)
    return problems


def is_test(path: Path) -> bool:
    """Say whether a file is left out: a test, a migration or a cache.

    Args:
        path: The file's path.

    Returns:
        True when nothing is asked of the file.
    """
    return any(part in ("tests", "test", "migrations", "__pycache__") for part in path.parts) \
        or path.name.startswith("test_") or path.name.endswith("_test.py") or path.name == "conftest.py"


def main(argv: list[str] | None = None) -> int:
    """Run the check from the command line.

    Args:
        argv: Arguments in place of the process's own, for tests.

    Returns:
        The exit code: 0 documented, 1 at least one gap, 2 no path given.
    """
    parser = argparse.ArgumentParser(description="Check that every public Python name is documented in full.")
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--private", action="store_true", help="also check names that start with an underscore")
    args = parser.parse_args(argv)
    if not args.paths:
        parser.print_usage(sys.stderr)
        return 2
    files: list[Path] = []
    for path in args.paths:
        files += sorted(path.rglob("*.py")) if path.is_dir() else [path]
    problems = [p for f in files if not is_test(f) for p in check_file(f, args.private)]
    for problem in problems:
        print(problem)
    if problems:
        print(f"{len(problems)} gap(s). A caller should not have to open a function to know what it takes, "
              "returns and raises.")
        return 1
    print(f"{sum(1 for f in files if not is_test(f))} file(s): every name checked is documented.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
