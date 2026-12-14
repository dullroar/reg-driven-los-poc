#!/usr/bin/env python3
"""Run me when: I inventory LOS setting evidence or check its reader migration."""

import argparse
import ast
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from los.suite_data import verify_release  # noqa: E402

FIELDS = ("kind", "key", "path", "reader", "test", "status", "owner", "reason", "evidence", "sha256")
MAPPING = Path("docs/rdd-mapping.csv")


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _digest(value: object) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def _rule_sites(root: Path) -> Counter:
    sites = Counter()
    paths = list((root / "src/los/rules").glob("ar*.py")) + list((root / "src/los/deadlines").rglob("*.py"))
    for path in paths:
        name = path.relative_to(root).as_posix()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=name)):
            if isinstance(node, ast.Constant):
                sites[(name, "python_literal", _digest(node.value))] += 1
            elif isinstance(node, ast.Compare):
                sites[(name, "python_comparison", _digest(ast.dump(node, include_attributes=False)))] += 1
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"get", "setdefault"}
                and len(node.args) >= 2
            ):
                sites[(name, "python_fallback", _digest(ast.dump(node, include_attributes=False)))] += 1
    return sites


def inventory(root: Path) -> list[dict[str, str]]:
    """List shipped settings and code files without claiming reader conversion."""
    verify_release(root)
    inventory_dir = root / "suite_data/inventory"
    candidates = [row for row in _rows(inventory_dir / "candidates.csv") if row["repository"] == "los"]
    dispositions = _rows(inventory_dir / "dispositions.csv")
    by_site = {row["site_id"]: row for row in dispositions}
    if len(by_site) != len(dispositions):
        raise ValueError("duplicate candidate disposition")
    for candidate in candidates:
        item = by_site.get(candidate["site_id"])
        if not item or not item["disposition"] or item["value_sha256"] != candidate["value_sha256"]:
            raise ValueError(f"unclassified candidate: {candidate['site_id']}")
    frozen = Counter(
        (row["path"], row["kind"], row["value_sha256"])
        for row in candidates
        if row["kind"] in {"python_literal", "python_comparison", "python_fallback"}
        and (re.fullmatch(r"src/los/rules/ar[^/]*\.py", row["path"]) or row["path"].startswith("src/los/deadlines/"))
    )
    additions = _rule_sites(root) - frozen
    if additions:
        raise ValueError(f"unclassified rule candidate: {next(iter(additions))}")
    projection = json.loads((root / "suite_data/projections/los.json").read_text(encoding="utf-8"))
    result = []
    for setting in projection["settings"]:
        evidence = setting["native_evidence"] or [{}]
        for item in evidence:
            for text in (item.get("native_path", ""), item.get("reader", ""), item.get("test", "")):
                for name in re.findall(r"(?:los/)?(?:src/|tests/|data/reference/)[^\s:;]+", text):
                    name = name.removeprefix("los/")
                    if not (root / name).is_file():
                        raise ValueError(f"missing evidence path: {name}")
            result.append(
                {
                    "kind": "setting",
                    "key": setting["key"],
                    "path": item.get("native_path", ""),
                    "reader": item.get("reader", ""),
                    "test": item.get("test", ""),
                    "status": "held",
                    "owner": "rdd-origination lead",
                    "reason": item.get("reason") or "Reader and test evidence are not established.",
                    "evidence": "",
                    "sha256": item.get("value_sha256", ""),
                }
            )
        if setting["key"].startswith("lender.") or setting["key"].startswith("policy.native."):
            encoded = json.dumps(setting, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            result.append(
                {
                    "kind": "decision_evidence",
                    "key": setting["key"],
                    "path": "suite_data/projections/los.json",
                    "reader": "",
                    "test": "",
                    "status": "held",
                    "owner": "rdd-origination lead",
                    "reason": "Registry record; native reader migration is not established.",
                    "evidence": json.dumps(
                        {"unit": setting["unit"], "selector": setting["selector"], "rows": setting["rows"]},
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    ),
                    "sha256": hashlib.sha256(encoded).hexdigest(),
                }
            )
    return sorted(result, key=lambda row: tuple(row[field] for field in FIELDS))


def validate_mapping(root: Path, expected: list[dict], actual: list[dict]) -> int:
    identity = ("kind", "key", "path", "evidence", "sha256")
    if Counter(tuple(row[k] for k in identity) for row in actual) != Counter(
        tuple(row[k] for k in identity) for row in expected
    ):
        raise ValueError("mapping differs from released evidence")
    pending = 0
    for row in actual:
        if row["status"] not in {"held", "mapped"} or not row["owner"] or not row["reason"]:
            raise ValueError(f"unclassified setting: {row['key']}")
        if row["status"] == "mapped":
            for field, prefix in (("reader", "src/"), ("test", "tests/")):
                path, separator, symbol = row[field].partition(":")
                if not path.startswith(prefix) or not separator or not symbol or not (root / path).is_file():
                    raise ValueError(f"missing mapped {field}: {row['key']}")
                tree = ast.parse((root / path).read_text(encoding="utf-8"))
                if symbol.split(".")[-1] not in {
                    n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                }:
                    raise ValueError(f"invalid mapped {field}: {row['key']}")
        elif row["kind"] == "setting":
            pending += 1
    return pending


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--inventory", action="store_true")
    mode.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    try:
        expected = inventory(ROOT)
        path = ROOT / MAPPING
        if args.write:
            if path.is_file():
                previous = _rows(path)
                identity = ("kind", "key", "path", "evidence", "sha256")
                if all(all(k in row for k in identity) for row in previous) and Counter(
                    tuple(row[k] for k in identity) for row in previous
                ) == Counter(tuple(row[k] for k in identity) for row in expected):
                    validate_mapping(ROOT, expected, previous)
                    expected = previous
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
                writer.writeheader()
                writer.writerows(expected)
        else:
            expected = _rows(path)
        pending = validate_mapping(ROOT, inventory(ROOT), expected)
        if args.strict and pending:
            raise ValueError(f"{pending} setting evidence rows are not converted")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"RDD coverage: {exc}", file=sys.stderr)
        return 1
    print(f"RDD coverage: {len(expected)} inventory rows; {pending} setting evidence rows unconverted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
