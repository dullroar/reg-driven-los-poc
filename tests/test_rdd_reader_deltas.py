"""Reviewed local reader deltas stay exact, visible and held."""

import collections
import hashlib
import importlib.util
import json
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def scanner():
    spec = importlib.util.spec_from_file_location("check_rdd_coverage_deltas", ROOT / "scripts/check_rdd_coverage.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def isolated(tmp_path):
    for directory in ("src/los/rules", "src/los/deadlines", "suite_data/inventory", "data/reference"):
        shutil.copytree(ROOT / directory, tmp_path / directory, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(ROOT / "src/los/rdd_reader_deltas.json", tmp_path / "src/los/rdd_reader_deltas.json")
    return tmp_path


def frozen(scanner, root):
    candidates = [
        row for row in scanner._rows(root / "suite_data/inventory/candidates.csv") if row["repository"] == "los"
    ]
    return collections.Counter(
        (row["path"], row["kind"], row["value_sha256"])
        for row in candidates
        if row["kind"] in {"python_literal", "python_comparison", "python_fallback"}
        and (re.fullmatch(r"src/los/rules/ar[^/]*\.py", row["path"]) or row["path"].startswith("src/los/deadlines/"))
    )


def _rewrite_receipt(scanner, root, change, monkeypatch):
    path = root / scanner.READER_DELTAS
    value = json.loads(path.read_bytes())
    change(value)
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    path.write_bytes(raw)
    monkeypatch.setattr(scanner, "READER_DELTAS_SHA256", hashlib.sha256(raw).hexdigest())


def test_exact_deltas_are_held_and_new_or_changed_occurrences_fail(scanner, isolated):
    original = frozen(scanner, isolated)
    assert scanner._held_reader_deltas(isolated, original) == 5
    path = isolated / "src/los/deadlines/rdd_rights.py"
    source = path.read_text()
    path.write_text(source + "\nNEW_UNREVIEWED_LITERAL = 'synthetic new reader site'\n")
    with pytest.raises(ValueError, match="changed reader delta"):
        scanner._held_reader_deltas(isolated, original)
    path.write_text(source + "\nADDITIONAL = None\n")
    with pytest.raises(ValueError, match="changed reader delta"):
        scanner._held_reader_deltas(isolated, original)
    path.write_text(source.replace('    "lender.d02.each_borrower_courtesy",\n', "", 1))
    with pytest.raises(ValueError, match="changed reader delta"):
        scanner._held_reader_deltas(isolated, original)
    path.write_text(source + "\n# Formatting does not create a reader.\n")
    assert scanner._held_reader_deltas(isolated, original) == 5
    extra = isolated / "src/los/rules/ar99_unreviewed.py"
    extra.write_text("NEW_UNREVIEWED_LITERAL = 'new source'\n")
    with pytest.raises(ValueError, match="unclassified rule candidate"):
        scanner._held_reader_deltas(isolated, original)


def test_changed_receipt_and_stale_baseline_rejected(scanner, isolated):
    original = frozen(scanner, isolated)
    receipt = isolated / scanner.READER_DELTAS
    receipt.write_bytes(receipt.read_bytes().replace(b'"status": "held"', b'"status": "done"', 1))
    with pytest.raises(ValueError, match="receipt digest mismatch"):
        scanner._held_reader_deltas(isolated, original)
    shutil.copy2(ROOT / scanner.READER_DELTAS, receipt)
    inventory = isolated / "suite_data/inventory/candidates.csv"
    inventory.write_bytes(inventory.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="baseline mismatch"):
        scanner._held_reader_deltas(isolated, original)


@pytest.mark.parametrize(
    "change",
    [
        lambda r: r["groups"].append(dict(r["groups"][0])),
        lambda r: r["groups"][0].update(path="src/los/rules/ar99_forged.py"),
        lambda r: r["groups"][0].update(occurrences=r["groups"][0]["occurrences"] + 1),
        lambda r: r["groups"][0].update(status="mapped"),
        lambda r: r["groups"].pop(),
    ],
)
def test_even_repinning_invalid_group_cannot_clear_the_hold(scanner, isolated, monkeypatch, change):
    original = frozen(scanner, isolated)
    _rewrite_receipt(scanner, isolated, change, monkeypatch)
    with pytest.raises(ValueError):
        scanner._held_reader_deltas(isolated, original)


def test_strict_refuses_receipts_even_with_zero_other_pending(scanner, isolated, monkeypatch, capsys):
    monkeypatch.setattr(scanner, "ROOT", isolated)
    monkeypatch.setattr(scanner, "inventory", lambda root: [])
    monkeypatch.setattr(scanner, "_rows", lambda path: [])
    monkeypatch.setattr(scanner, "validate_mapping", lambda root, expected, actual: 0)
    monkeypatch.setattr("sys.argv", ["check_rdd_coverage.py", "--strict"])
    assert scanner.main() == 1
    assert "5 local reader groups remain held" in capsys.readouterr().err
