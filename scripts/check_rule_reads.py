#!/usr/bin/env python3
"""Check that each fact and parameter that a rule reads is in the catalog.

Run me when: I wrote or changed a rule in `src/los/rules/`, or a gate names `scripts/check_rule_reads.py`.

A rule reads data only through its context: `ctx.fact("entity", entity_id, "attribute")` and
`ctx.param("name")`. Unit tests use dictionaries, so a rule can read an attribute that no screen can
collect and no table can store. This check reads the rule source and fails when:

- `ctx.fact(...)` names an (entity, attribute) pair that is not in `data/reference/attributes.csv` or in a
  file of `data/reference/attributes.d/`;
- `ctx.param(...)` names a parameter that is not in a file of `data/reference/parameters/` and is not an
  annual table name of the form `<table>.<year>.<key>` (a name with two dots);
- the entity or the attribute or the parameter name is not a plain text in the source (the check cannot
  follow a variable; use a plain text, or put `# check_rule_reads: ignore` on the line and say why).

Usage: python3 scripts/check_rule_reads.py [FILE ...]   (default: every file in src/los/rules/)
Exit 0 pass, 1 fail. Standard library only.
"""

from __future__ import annotations

import ast
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "data" / "reference"


def read_column_pairs(files: list[Path], columns: tuple[str, ...]) -> set[tuple[str, ...]]:
    found = set()
    for path in files:
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                found.add(tuple((row.get(column) or "").strip() for column in columns))
    return found


def catalog(reference: Path = REFERENCE) -> tuple[set[tuple[str, ...]], set[tuple[str, ...]]]:
    attribute_files = [reference / "attributes.csv", *sorted((reference / "attributes.d").glob("*.csv"))]
    attributes = read_column_pairs([f for f in attribute_files if f.is_file()], ("entity", "attribute"))
    parameters = read_column_pairs(sorted((reference / "parameters").glob("*.csv")), ("parameter",))
    return attributes, parameters


def text_of(node: ast.expr) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def problems_in(path: Path, attributes: set, parameters: set) -> list[str]:
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    found = []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        if "check_rule_reads: ignore" in lines[node.lineno - 1]:
            continue
        where = f"{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}:{node.lineno}"
        if node.func.attr == "fact" and len(node.args) >= 3:
            entity, attribute = text_of(node.args[0]), text_of(node.args[2])
            if entity is None or attribute is None:
                found.append(f"{where}: ctx.fact needs the entity and the attribute as plain texts")
            elif (entity, attribute) not in attributes:
                found.append(f"{where}: {entity}.{attribute} is not in the attribute catalog")
        elif node.func.attr == "param" and node.args:
            name = text_of(node.args[0])
            if name is None:
                found.append(f"{where}: ctx.param needs the name as a plain text")
            elif (name,) not in parameters and name.count(".") != 2:
                found.append(f"{where}: parameter {name} is not in data/reference/parameters/")
    return found


def main(argv: list[str]) -> int:
    files = [Path(arg).resolve() for arg in argv] or sorted((ROOT / "src" / "los" / "rules").glob("ar*.py"))
    attributes, parameters = catalog()
    if not attributes:
        print("the attribute catalog (data/reference/attributes.csv) is missing or empty")
        return 1
    found = [problem for path in files for problem in problems_in(path, attributes, parameters)]
    for problem in found:
        print(problem)
    print(f"{len(files)} rule file(s), {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
