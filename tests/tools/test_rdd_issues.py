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
        "suite_data/contracts/issue-disposition.json",
        "suite_data/inventory/issues.csv",
        "suite_data/inventory/policy.csv",
        "docs/rdd-issues.json",
        "docs/rdd-issues.csv",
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
