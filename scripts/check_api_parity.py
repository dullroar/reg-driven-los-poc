#!/usr/bin/env python3
"""Check that every function of the screens is also a call of the programming interface (the API).

Run me when: I added or changed an operation, a web route or an API route, or a step gate names this script.

The product can run with no screens ("headless"). The design makes that true by construction:

- An operation is a function in `src/los/operations/` with the decorator `@operation(...)`. It is one thing
  that a client can do: one query or one command.
- The API (`src/los/api/`) gives one HTTP route to each operation. It holds no logic.
- The screens (`src/los/web/`) reach the product only through operations.

So a screen can not do a thing that an API client can not do. This script proves the three points from the
source text, with no import of the product:

1. The registry is sound. Each `@operation("area.verb", "GET" or "POST", "/path", summary="...")` gives its
   name, method and path as plain text, so that this script can read them. Names are unique. A method and
   path pair is unique.
2. The import rule. A module in `src/los/web/` imports from the package `los` only `los.operations`,
   `los.api` and `los.web`. A module in `src/los/api/` imports only `los.operations` and `los.api`. No
   module of the two imports `sqlite3`.
3. A screen names an operation that exists. Each call of `operate(...)` or `call_operation(...)` in
   `src/los/web/` gives the operation name as plain text, and the name is in the registry. A line with the
   comment `# check_api_parity: ignore (<reason>)` is not checked.
4. Each operation has an API test: a test in `tests/api/` carries `pytest.mark.operation("<name>")`.

Usage:
  check_api_parity.py [--require NAME ...] [--docs] [--root DIR]
      --require   each name must be an operation with a test (a step gate names the operations of its step)
      --docs      `docs/api.md` must hold each line of the table that the command `table` prints
  check_api_parity.py table [--root DIR]
      print the table of operations as Markdown

Standard library only. It changes nothing.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OPERATIONS = "src/los/operations"
WEB = "src/los/web"
API = "src/los/api"
API_TESTS = "tests/api"
DOC = "docs/api.md"
PREFIX = "/api/v1"
NAME = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+")
PATH = re.compile(r"(/([a-z0-9-]+|\{[a-z_][a-z0-9_]*\}))+")
METHODS = ("GET", "POST")
# What a module of each folder may import from the package `los`.
ALLOWED = {WEB: ("los.operations", "los.api", "los.web"), API: ("los.operations", "los.api")}
BANNED = ("sqlite3",)
CALLERS = ("operate", "call_operation")
IGNORE = "# check_api_parity: ignore"


@dataclass
class Operation:
    name: str
    method: str
    path: str
    summary: str
    roles: tuple[str, ...] = ()
    public: bool = False
    body: dict[str, str] = field(default_factory=dict)
    where: str = ""


def parse(path: Path, problems: list[str], root: Path) -> ast.Module | None:
    try:
        return ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError as error:
        problems.append(f"{path.relative_to(root)}: can not read the file as Python: {error.msg}")
        return None


def python_files(folder: Path) -> list[Path]:
    return sorted(folder.rglob("*.py")) if folder.is_dir() else []


def text_of(node: ast.AST | None) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def called_name(node: ast.Call) -> str:
    """The last part of the name that a call uses: `operation` for `operation(...)` and for `x.operation(...)`."""
    func = node.func
    return func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""


# ------------------------------------------------------------------------------------------------ registry


def read_decorator(call: ast.Call, where: str, problems: list[str]) -> Operation | None:
    texts = [text_of(arg) for arg in call.args]
    if len(texts) != 3 or None in texts:
        problems.append(f"{where}: @operation needs three plain texts: the name, the method and the path")
        return None
    found = Operation(texts[0], texts[1], texts[2], "", where=where)
    for keyword in call.keywords:
        value = keyword.value
        if keyword.arg == "summary":
            found.summary = text_of(value) or ""
        elif keyword.arg == "roles":
            items = value.elts if isinstance(value, ast.Tuple | ast.List) else None
            roles = [text_of(item) for item in items] if items is not None else [None]
            if None in roles:
                problems.append(f"{where}: `roles` of {found.name} must be a tuple of plain texts")
            else:
                found.roles = tuple(roles)
        elif keyword.arg == "public":
            if not (isinstance(value, ast.Constant) and isinstance(value.value, bool)):
                problems.append(f"{where}: `public` of {found.name} must be True or False")
            else:
                found.public = value.value
        elif keyword.arg == "body":
            pairs = list(zip(value.keys, value.values, strict=True)) if isinstance(value, ast.Dict) else None
            fields = {text_of(key): text_of(item) for key, item in pairs} if pairs is not None else {None: None}
            if None in fields or None in fields.values():
                problems.append(f"{where}: `body` of {found.name} must be a dict of plain texts")
            else:
                found.body = fields
        else:
            problems.append(f"{where}: @operation of {found.name} has the unknown argument `{keyword.arg}`")
    return found


def read_registry(root: Path, problems: list[str]) -> dict[str, Operation]:
    """Return each operation that a decorator in `src/los/operations/` declares, by name."""
    registry: dict[str, Operation] = {}
    routes: dict[tuple[str, str], str] = {}
    for path in python_files(root / OPERATIONS):
        tree = parse(path, problems, root)
        for node in ast.walk(tree) if tree else []:
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            for decorator in node.decorator_list:
                if not (isinstance(decorator, ast.Call) and called_name(decorator) == "operation"):
                    continue
                where = f"{path.relative_to(root)}:{decorator.lineno}"
                found = read_decorator(decorator, where, problems)
                if found is None:
                    continue
                if not NAME.fullmatch(found.name):
                    problems.append(f"{where}: the name `{found.name}` must have the form `area.verb`")
                if found.method not in METHODS:
                    problems.append(f"{where}: the method of {found.name} must be GET (a query) or POST (a command)")
                if not PATH.fullmatch(found.path):
                    problems.append(f"{where}: the path `{found.path}` of {found.name} is not a valid path")
                if not found.summary.strip():
                    problems.append(f"{where}: {found.name} has no `summary`")
                if found.public and found.roles:
                    problems.append(f"{where}: {found.name} is public and names roles; use one of the two")
                if found.method == "GET" and found.body:
                    problems.append(f"{where}: {found.name} is a query (GET) and can not have a body")
                if found.name in registry:
                    problems.append(f"{where}: the name {found.name} is also at {registry[found.name].where}")
                    continue
                route = (found.method, re.sub(r"\{[^}]*\}", "{}", found.path))
                if route in routes:
                    problems.append(f"{where}: {found.method} {found.path} is also the route of {routes[route]}")
                routes[route] = found.name
                registry[found.name] = found
    return registry


# --------------------------------------------------------------------------------------------- import rule


def module_name(path: Path, root: Path) -> str:
    """`src/los/web/routes/home.py` gives `los.web.routes.home`; an `__init__.py` gives its package."""
    parts = list(path.relative_to(root / "src").with_suffix("").parts)
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def imported_modules(tree: ast.Module, path: Path, root: Path) -> list[tuple[int, str]]:
    """Return (line, absolute module name) for each import of the file. A relative import is made absolute."""
    package = module_name(path, root)
    if path.name != "__init__.py":
        package = package.rpartition(".")[0]
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(node.lineno, alias.name) for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parent = package.split(".")[: len(package.split(".")) - (node.level - 1)]
                base = ".".join([*parent, base] if base else parent)
            # `from los import facts` imports the module `los.facts`: check each name under the base too.
            found += [(node.lineno, base)] if base != "los" else []
            found += [(node.lineno, f"{base}.{alias.name}") for alias in node.names if base == "los"]
    return found


def check_imports(root: Path, problems: list[str]) -> None:
    for folder, allowed in ALLOWED.items():
        for path in python_files(root / folder):
            tree = parse(path, problems, root)
            for line, name in imported_modules(tree, path, root) if tree else []:
                where = f"{path.relative_to(root)}:{line}"
                if name.split(".")[0] in BANNED:
                    problems.append(f"{where}: `{name}` is not allowed here; the data is behind an operation")
                inside = name == "los" or name.startswith("los.")
                if inside and not any(name == root_name or name.startswith(root_name + ".") for root_name in allowed):
                    problems.append(
                        f"{where}: the import of `{name}` is not allowed. A module in `{folder}` reaches the "
                        f"product only through `los.operations`: add an operation, then call it"
                    )


# -------------------------------------------------------------------------------------- calls by the screens


def check_calls(root: Path, registry: dict[str, Operation], problems: list[str]) -> set[str]:
    """Check each operation call in the web folder. Return the names that the screens use."""
    used: set[str] = set()
    for path in python_files(root / WEB):
        tree = parse(path, problems, root)
        lines = path.read_text(encoding="utf-8").splitlines()
        for node in ast.walk(tree) if tree else []:
            if not (isinstance(node, ast.Call) and called_name(node) in CALLERS):
                continue
            if IGNORE in lines[node.lineno - 1]:
                continue
            where = f"{path.relative_to(root)}:{node.lineno}"
            keyword = next((text_of(item.value) for item in node.keywords if item.arg == "name"), None)
            name = keyword or next((text for text in map(text_of, node.args) if text is not None), None)
            if name is None:
                problems.append(
                    f"{where}: give the operation name as plain text, so that this check can read it "
                    f"(or add `{IGNORE} (<reason>)` on the line)"
                )
            elif name not in registry:
                problems.append(f"{where}: `{name}` is not an operation in `{OPERATIONS}`")
            else:
                used.add(name)
    return used


# --------------------------------------------------------------------------------------------------- tests


def tested_operations(root: Path, problems: list[str]) -> set[str]:
    """Return each name in a `pytest.mark.operation("...")` of `tests/api/`."""
    found: set[str] = set()
    for path in python_files(root / API_TESTS):
        tree = parse(path, problems, root)
        for node in ast.walk(tree) if tree else []:
            if isinstance(node, ast.Call) and called_name(node) == "operation":
                found |= {text for text in map(text_of, node.args) if text is not None}
    return found


# ---------------------------------------------------------------------------------------------------- docs


def table(registry: dict[str, Operation]) -> list[str]:
    lines = ["| Operation | Method | Path | Roles | Body | Summary |", "| --- | --- | --- | --- | --- | --- |"]
    for name in sorted(registry):
        item = registry[name]
        roles = "no user needed" if item.public else ", ".join(item.roles) or "any user"
        body = ", ".join(f"`{key}`: {kind}" for key, kind in item.body.items())
        lines.append(f"| `{name}` | {item.method} | `{PREFIX}{item.path}` | {roles} | {body} | {item.summary} |")
    return lines


def check_docs(root: Path, registry: dict[str, Operation], problems: list[str]) -> None:
    path = root / DOC
    if not path.is_file():
        problems.append(f"{DOC}: the file is missing")
        return
    have = set(path.read_text(encoding="utf-8").splitlines())
    missing = [line for line in table(registry) if line not in have]
    if missing:
        problems.append(
            f"{DOC}: {len(missing)} line(s) differ from the output of the command `table`; first: {missing[0]}"
        )


# ---------------------------------------------------------------------------------------------------- main


def check(root: Path, require: list[str] | None = None, docs: bool = False) -> tuple[list[str], list[str]]:
    """Return (problems, information lines)."""
    problems: list[str] = []
    registry = read_registry(root, problems)
    if not registry:
        problems.append(f"{OPERATIONS}: no operation is registered")
    check_imports(root, problems)
    used = check_calls(root, registry, problems)
    tested = tested_operations(root, problems)
    for name in sorted(set(registry) - tested):
        mark = f'pytest.mark.operation("{name}")'
        problems.append(f"{registry[name].where}: {name} has no API test: no test in `{API_TESTS}` has {mark}")
    for name in sorted(tested - set(registry)):
        problems.append(f"{API_TESTS}: a test marks `{name}`, which is not an operation")
    for name in require or []:
        if name not in registry:
            problems.append(f"required: `{name}` is not an operation in `{OPERATIONS}`")
    if docs:
        check_docs(root, registry, problems)
    unused = sorted(set(registry) - used)
    information = [f"operations: {len(registry)}; used by the screens: {len(used)}; with an API test: {len(tested)}"]
    if unused and python_files(root / WEB):
        information.append("the API can do these and no screen does: " + ", ".join(unused))
    return problems, information


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", nargs="?", choices=["table"], help="print the table of operations")
    parser.add_argument("--require", nargs="*", default=[], metavar="NAME")
    parser.add_argument("--docs", action="store_true")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.command == "table":
        print("\n".join(table(read_registry(root, []))))
        return 0
    problems, information = check(root, args.require, args.docs)
    for line in [*problems, *information]:
        print(line)
    print(f"check_api_parity: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
