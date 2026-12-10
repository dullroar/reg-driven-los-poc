#!/usr/bin/env python3
"""Check that each specification ID has code and a test, or a recorded reason why not.

Run me when: a step gate names `scripts/trace.py`, or I want the list of specification IDs and their coverage.

The specification (`docs/spec/regulation-driven-loan-origination-requirements.md`) gives an ID to each rule,
deadline, gate, notice, control and acceptance test (AR-03, DL-01, G-05, N-01, IC-3, AT-08, ...) and to each
requirement (001 to 225). This script reads those IDs from the specification text and looks for the markers
that the code and the tests carry:

  code:   implements("AR-03")              a call or a decorator, anywhere under src/
  data:   a CSV file under data/reference/ with a column `spec_id` (an ID that is implemented as a data row)
  tests:  pytest.mark.spec("AR-03")        on a test, a class or as `pytestmark`, anywhere under tests/
  later:  docs/spec/deferred.csv           columns `id,reason`: an ID that this proof of concept does not build

Commands:
  ids [--kind KIND]        Print the IDs that the specification defines, with the count for each kind.
  require ID [ID ...]      Exit 1 unless each ID has code (or data) and a test. An AT-nn ID needs only a test.
                           A 3-digit requirement ID needs only code or data.
  coverage [--strict]      Print the state of every rule-like ID. With --strict, exit 1 if one is `missing`.
  reqs [--strict]          Print the state of requirements 001 to 225. With --strict, exit 1 if one is `missing`.
  matrix                   Print the full traceability table as Markdown (for docs/traceability.md).

Standard library only. It reads files; it changes nothing.
"""

from __future__ import annotations

import argparse
import ast
import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "docs" / "spec" / "regulation-driven-loan-origination-requirements.md"
DEFERRED = ROOT / "docs" / "spec" / "deferred.csv"

ID_TEXT = r"(?:[A-Z]{1,3}-R?\d+[a-z]?|\d{3})"
ROW = re.compile(rf"^\| ({ID_TEXT}) \| ?([^|]*)")
HEADING = re.compile(rf"^#### ({ID_TEXT}) (.*)$")
BULLET = re.compile(rf"^- \*\*({ID_TEXT})(?: \([A-Z]\))?\.\*\* (.*)$")

# Kinds that need code and a test. AT needs only a test. OI (open issues) and EV (events) are listed, not checked:
# an open issue is a question, and each event is proved through the deadlines that it starts or stops.
RULE_KINDS = ("AR", "DL", "DL-R", "G", "N", "N-R", "IC", "F", "MI", "DT", "CD", "WF", "CAL", "RR")
TEST_ONLY_KINDS = ("AT",)


def kind_of(spec_id: str) -> str:
    """AR-03 -> AR, DL-R1 -> DL-R, 012 -> REQ."""
    if spec_id.isdigit():
        return "REQ"
    prefix, rest = spec_id.split("-", 1)
    return f"{prefix}-R" if rest.startswith("R") else prefix


def spec_ids(text: str) -> dict[str, str]:
    """Return {ID: short title} for each ID that the specification defines (first definition wins)."""
    found: dict[str, str] = {}
    for line in text.splitlines():
        match = ROW.match(line) or HEADING.match(line) or BULLET.match(line)
        if match and match.group(1) not in found:
            title = re.sub(r"\*\*|`", "", match.group(2)).strip()
            found[match.group(1)] = title[:90]
    return found


def call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


def markers(folder: Path, name: str) -> dict[str, set[str]]:
    """Return {ID: {files}} for each string argument of a call `name(...)` in the Python files of folder."""
    found: dict[str, set[str]] = {}
    for path in sorted(folder.rglob("*.py")) if folder.exists() else []:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as err:
            raise SystemExit(f"trace.py: cannot parse {path.relative_to(ROOT)}: {err}") from None
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and call_name(node) == name:
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        found.setdefault(arg.value, set()).add(str(path.relative_to(ROOT)))
    return found


def data_markers(folder: Path) -> dict[str, set[str]]:
    """Return {ID: {files}} from the `spec_id` column of the CSV files in folder. A cell can hold several IDs."""
    found: dict[str, set[str]] = {}
    for path in sorted(folder.rglob("*.csv")) if folder.exists() else []:
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                for spec_id in re.findall(ID_TEXT, row.get("spec_id") or ""):
                    found.setdefault(spec_id, set()).add(str(path.relative_to(ROOT)))
    return found


def deferred() -> dict[str, str]:
    if not DEFERRED.exists():
        return {}
    with DEFERRED.open(encoding="utf-8", newline="") as handle:
        return {row["id"]: row["reason"] for row in csv.DictReader(handle)}


class Trace:
    """All marker data, read once."""

    def __init__(self, root: Path = ROOT, spec: Path = SPEC):
        self.ids = spec_ids(spec.read_text(encoding="utf-8"))
        self.code = markers(root / "src", "implements")
        for spec_id, files in data_markers(root / "data" / "reference").items():
            self.code.setdefault(spec_id, set()).update(files)
        self.tests = markers(root / "tests", "spec")
        self.deferred = deferred()

    def state(self, spec_id: str) -> str:
        """`done`, `deferred`, or `missing: <what>`."""
        kind = kind_of(spec_id)
        # Catalog evidence does not prove implementation of a deferred Part I requirement.
        if kind == "REQ" and spec_id in self.deferred:
            return "deferred"
        need_code = kind not in TEST_ONLY_KINDS
        need_test = kind != "REQ"
        lacks = []
        if need_code and spec_id not in self.code:
            lacks.append("code")
        if need_test and spec_id not in self.tests:
            lacks.append("test")
        if not lacks:
            return "done"
        if spec_id in self.deferred:
            return "deferred"
        return "missing: " + " and ".join(lacks)

    def unknown(self, wanted: list[str]) -> list[str]:
        return [i for i in wanted if i not in self.ids]


def report(trace: Trace, wanted: list[str], strict: bool) -> int:
    states = {spec_id: trace.state(spec_id) for spec_id in wanted}
    for spec_id, state in states.items():
        if state != "done":
            print(f"{spec_id:8} {state:22} {trace.ids[spec_id]}")
    counts = Counter(state.split(":")[0] for state in states.values())
    print(f"total {len(states)}: " + ", ".join(f"{count} {name}" for name, count in sorted(counts.items())))
    return 1 if strict and counts.get("missing") else 0


def cmd_ids(trace: Trace, kind: str | None) -> int:
    for spec_id, title in trace.ids.items():
        if kind is None or kind_of(spec_id) == kind:
            print(f"{spec_id:8} {title}")
    counts = Counter(kind_of(spec_id) for spec_id in trace.ids)
    print("counts: " + ", ".join(f"{name} {count}" for name, count in sorted(counts.items())))
    return 0


def cmd_require(trace: Trace, wanted: list[str]) -> int:
    bad = [f"{spec_id}: not an ID of the specification" for spec_id in trace.unknown(wanted)]
    for spec_id in wanted:
        if spec_id in trace.ids and trace.state(spec_id).startswith(("missing", "deferred")):
            bad.append(f"{spec_id}: {trace.state(spec_id)}")
    for line in bad:
        print(line)
    if not bad:
        print(f"ok: {len(wanted)} ID(s) have their markers")
    return 1 if bad else 0


def cmd_matrix(trace: Trace) -> int:
    print("| ID | Title | State | Code or data | Tests |")
    print("| --- | --- | --- | --- | --- |")
    for spec_id, title in trace.ids.items():
        if kind_of(spec_id) in ("OI", "EV"):
            continue
        code = ", ".join(sorted(trace.code.get(spec_id, ()))) or "-"
        tests = ", ".join(sorted(trace.tests.get(spec_id, ()))) or "-"
        state = trace.state(spec_id)
        if state == "deferred":
            state = f"deferred: {trace.deferred[spec_id]}"
        print(f"| {spec_id} | {title.replace('|', '/')} | {state} | {code} | {tests} |")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ids").add_argument("--kind")
    sub.add_parser("require").add_argument("ids", nargs="+")
    sub.add_parser("coverage").add_argument("--strict", action="store_true")
    sub.add_parser("reqs").add_argument("--strict", action="store_true")
    sub.add_parser("matrix")
    args = parser.parse_args(argv)
    trace = Trace()
    if args.command == "ids":
        return cmd_ids(trace, args.kind)
    if args.command == "require":
        return cmd_require(trace, args.ids)
    if args.command == "coverage":
        wanted = [i for i in trace.ids if kind_of(i) in RULE_KINDS + TEST_ONLY_KINDS]
        return report(trace, wanted, args.strict)
    if args.command == "reqs":
        return report(trace, [i for i in trace.ids if kind_of(i) == "REQ"], args.strict)
    return cmd_matrix(trace)


if __name__ == "__main__":
    sys.exit(main())
