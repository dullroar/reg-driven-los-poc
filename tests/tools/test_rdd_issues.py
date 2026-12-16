"""Check the current issue reconciliation and negative paths."""

import json
import shutil
from pathlib import Path

import pytest

ROOT = next(folder for folder in Path(__file__).resolve().parents if (folder / "suite_data").is_dir())


def test_current_frozen_snapshot(script):
    rows, seeds = script("scripts/check_rdd_issues.py").check_document(ROOT)
    assert len(rows) == 63
    assert {row["seed_id"] for row in rows} == set(seeds)


def test_missing_seed_and_unproved_closure_are_rejected(script, tmp_path):
    module = script("scripts/check_rdd_issues.py")
    (tmp_path / "plans/rdd-origination").mkdir(parents=True)
    for name in (
        "suite.lock.json",
        "suite_data/contracts/issue-disposition.json",
        "suite_data/inventory/issues.csv",
        "suite_data/inventory/policy.csv",
        "docs/rdd-issues.json",
        "docs/rdd-issues.csv",
        "docs/rdd-mapping.csv",
    ):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    path = tmp_path / "docs/rdd-issues.json"
    original = path.read_bytes()
    for change, reason in (
        (lambda rows: rows.pop(), "missing or duplicate"),
        (lambda rows: rows[0].update(status="resolved"), "unsupported closure"),
    ):
        document = json.loads(original)
        change(document["records"])
        path.write_text(json.dumps(document), encoding="utf-8")
        with pytest.raises(ValueError, match=reason):
            module.check_document(tmp_path)


def test_live_ledger_rejects_missing_evidence_and_invalid_disposition(script, tmp_path):
    import csv

    module = script("scripts/check_rdd_issues.py")
    (tmp_path / "plans/rdd-origination").mkdir(parents=True)
    for name in (
        "suite.lock.json",
        "suite_data/contracts/issue-disposition.json",
        "suite_data/inventory/issues.csv",
        "suite_data/inventory/policy.csv",
        "docs/rdd-issues.json",
        "docs/rdd-issues.csv",
        "docs/rdd-mapping.csv",
    ):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    path = tmp_path / "docs/rdd-issues.csv"
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    for field, value, reason in (
        ("live_disposition", "resolved", "invalid live"),
        ("live_residual", "", "missing live"),
        ("counsel_review_required_before_production", "false", "missing counsel"),
    ):
        changed = [row.copy() for row in rows]
        changed[0][field] = value
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(changed)
        with pytest.raises(ValueError, match=reason):
            module.check_document(tmp_path)


def test_live_rows_and_archive_are_checked(script, tmp_path):
    import csv

    module = script("scripts/check_rdd_issues.py")
    for name in (
        "suite.lock.json",
        "suite_data/contracts/issue-disposition.json",
        "suite_data/inventory/issues.csv",
        "suite_data/inventory/policy.csv",
        "docs/rdd-issues.json",
        "docs/rdd-issues.csv",
        "docs/rdd-mapping.csv",
    ):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    path = tmp_path / "docs/rdd-issues.csv"
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    for row in rows:
        for ref in row["live_evidence"].split(" | "):
            if ref.startswith("https://"):
                continue
            rel = ref.split(":", 1)[0]
            target = tmp_path / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.symlink_to(ROOT / rel)
    assert len(module.check_document(tmp_path)[0]) == 63
    for field, value, reason in (
        ("live_disposition", "evidence_review_required", "invalid live"),
        ("live_disposition", "policy_implemented", "invalid live"),
        ("live_wire_scope", "foundation-1.1:anything", "unsupported Foundation"),
        ("live_evidence", "docs/spec/issues/missing.md", "missing native issue evidence"),
        ("owner", "changed", "CSV and Foundation"),
    ):
        changed = [row.copy() for row in rows]
        changed[0][field] = value
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(changed)
        with pytest.raises(ValueError, match=reason):
            module.check_document(tmp_path)
    scoped = [row.copy() for row in rows]
    entry = next(row for row in scoped if row["id"] == "LOS-012")
    for field, value in (("live_wire_scope", ""), ("live_wire_scope", "foundation-1.1:vmi-minimized")):
        changed = [row.copy() for row in scoped]
        next(row for row in changed if row["id"] == entry["id"])[field] = value
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(changed)
        with pytest.raises(ValueError, match="wire scope"):
            module.check_document(tmp_path)
