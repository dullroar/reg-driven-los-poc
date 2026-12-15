"""Reviewed local reader deltas stay exact, visible and held."""

import collections
import hashlib
import importlib.util
import json
import re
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
def isolated(tmp_path, scanner, monkeypatch):
    """Build a fixed synthetic receipt independent of the live reviewed receipt."""
    inventory = tmp_path / "suite_data/inventory/candidates.csv"
    inventory.parent.mkdir(parents=True)
    inventory.write_text("repository,path,kind,value_sha256\n")
    paths = [
        "src/los/deadlines/rdd_rights.py",
        "src/los/deadlines/flood_duties.py",
        "src/los/rules/ar01_synthetic.py",
        "src/los/rules/ar02_synthetic.py",
        "src/los/rules/ar03_synthetic.py",
        "src/los/rules/ar04_synthetic.py",
    ]
    for name in paths:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('VALUES = [\n    "lender.d02.each_borrower_courtesy",\n    "synthetic-second",\n]\n')
    additions = scanner._rule_sites(tmp_path)
    groups = []
    for name in sorted(paths):
        values = [(kind, digest, count) for (path, kind, digest), count in additions.items() if path == name]
        groups.append(
            dict(
                path=name,
                tuples=len(values),
                occurrences=sum(v[2] for v in values),
                sha256=scanner._digest(sorted(values)),
                source_step="synthetic",
                focused_test="tests/test_synthetic.py",
                reason="Synthetic reader review",
                status="held",
            )
        )
    receipt = dict(
        version=1, baseline_candidates_sha256=hashlib.sha256(inventory.read_bytes()).hexdigest(), groups=groups
    )
    path = tmp_path / scanner.READER_DELTAS
    path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    monkeypatch.setattr(scanner, "READER_DELTAS_SHA256", hashlib.sha256(path.read_bytes()).hexdigest())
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
    assert scanner._held_reader_deltas(isolated, original) == 6
    path = isolated / "src/los/deadlines/rdd_rights.py"
    source = path.read_text()
    path.write_text(source + "\nNEW_UNREVIEWED_LITERAL = 'synthetic new reader site'\n")
    with pytest.raises(ValueError, match="changed reader delta"):
        scanner._held_reader_deltas(isolated, original)
    path.write_text(source + "\nADDITIONAL = None\n")
    with pytest.raises(ValueError, match="changed reader delta"):
        scanner._held_reader_deltas(isolated, original)
    path.write_text(source.replace("synthetic-second", "synthetic-altered"))
    with pytest.raises(ValueError, match="changed reader delta"):
        scanner._held_reader_deltas(isolated, original)
    path.write_text(source.replace('    "lender.d02.each_borrower_courtesy",\n', "", 1))
    with pytest.raises(ValueError, match="changed reader delta"):
        scanner._held_reader_deltas(isolated, original)
    path.write_text(source + "\n# Formatting does not create a reader.\n")
    assert scanner._held_reader_deltas(isolated, original) == 6
    extra = isolated / "src/los/rules/ar99_unreviewed.py"
    extra.write_text("NEW_UNREVIEWED_LITERAL = 'new source'\n")
    with pytest.raises(ValueError, match="unclassified rule candidate"):
        scanner._held_reader_deltas(isolated, original)


def test_changed_receipt_and_stale_baseline_rejected(scanner, isolated, monkeypatch):
    original = frozen(scanner, isolated)
    receipt = isolated / scanner.READER_DELTAS
    original_bytes = receipt.read_bytes()
    receipt.write_bytes(receipt.read_bytes().replace(b'"status": "held"', b'"status": "done"', 1))
    with pytest.raises(ValueError, match="receipt digest mismatch"):
        scanner._held_reader_deltas(isolated, original)
    receipt.write_bytes(original_bytes)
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
        lambda r: r["groups"].pop(2),
        lambda r: r["groups"][2].update(sha256="0" * 64),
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
    assert "6 local reader groups remain held" in capsys.readouterr().err


def test_flood_reader_group_is_exact_and_held(scanner, isolated):
    original = frozen(scanner, isolated)
    receipt = json.loads((isolated / scanner.READER_DELTAS).read_bytes())
    group = next(g for g in receipt["groups"] if g["path"] == "src/los/deadlines/flood_duties.py")
    assert group["status"] == "held"
    assert group["source_step"] == "synthetic"
    assert group["focused_test"] == "tests/test_synthetic.py"
    assert (group["tuples"], group["occurrences"], group["sha256"]) == (
        2,
        2,
        "a8a983293bf6a7203a0ae5d300045fc9d9c646e8193709061f4913232dce39b0",
    )
    assert scanner._held_reader_deltas(isolated, original) == 6
    path = isolated / group["path"]
    source = path.read_text()
    path.write_text(source + "\nUNREVIEWED_FLOOD_SITE = 'changed'\n")
    with pytest.raises(ValueError, match="changed reader delta"):
        scanner._held_reader_deltas(isolated, original)


def test_verified_delta_requires_existing_focused_test(scanner, isolated, monkeypatch):
    original = frozen(scanner, isolated)
    _rewrite_receipt(scanner, isolated, lambda r: r["groups"][0].update(status="verified"), monkeypatch)
    with pytest.raises(ValueError, match="missing focused test"):
        scanner._held_reader_deltas(isolated, original)
    receipt = json.loads((isolated / scanner.READER_DELTAS).read_bytes())
    test = isolated / receipt["groups"][0]["focused_test"]
    test.parent.mkdir(parents=True, exist_ok=True)
    test.write_text("def test_review(): pass\n")
    assert scanner._held_reader_deltas(isolated, original) == 5
    _rewrite_receipt(scanner, isolated, lambda r: r["groups"][0].update(sha256="0" * 64), monkeypatch)
    with pytest.raises(ValueError, match="changed reader delta"):
        scanner._held_reader_deltas(isolated, original)


def test_all_held_mapping_kinds_count_and_boundary_needs_metadata(scanner, tmp_path):
    row = dict(
        kind="decision_evidence",
        key="d",
        path="p",
        evidence="e",
        sha256="s",
        status="held",
        owner="owner",
        reason="reason",
        reader="",
        test="",
    )
    assert scanner.validate_mapping(tmp_path, [row], [row]) == 1
    for field in ("owner", "reason"):
        invalid = dict(row, status="verified_boundary", **{field: "   "})
        with pytest.raises(ValueError, match="unclassified"):
            scanner.validate_mapping(tmp_path, [row], [invalid])


def test_committed_verified_groups_match_current_sites(scanner):
    """Only reviewed groups in the pinned receipt can claim current verification."""
    receipt_path = ROOT / scanner.READER_DELTAS
    raw = receipt_path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == scanner.READER_DELTAS_SHA256
    receipt = json.loads(raw)
    additions = scanner._rule_sites(ROOT) - frozen(scanner, ROOT)
    for group in receipt["groups"]:
        if group["status"] != "verified":
            continue
        values = [(kind, digest, count) for (path, kind, digest), count in additions.items() if path == group["path"]]
        assert values and group["tuples"] == len(values)
        assert group["occurrences"] == sum(value[2] for value in values)
        assert group["sha256"] == scanner._digest(sorted(values))
        assert (ROOT / group["focused_test"]).is_file()


def test_live_receipt_covers_all_current_held_groups(scanner):
    receipt = json.loads((ROOT / scanner.READER_DELTAS).read_bytes())
    groups = receipt["groups"]
    assert len(groups) == 22
    assert all(group["status"] == "held" for group in groups)
    assert scanner._held_reader_deltas(ROOT, frozen(scanner, ROOT)) == sum(
        group["status"] == "held" for group in groups
    )
    flood = next(group for group in groups if group["path"] == "src/los/deadlines/flood_duties.py")
    assert flood["source_step"].startswith("07i-flood-order")
    assert flood["focused_test"] == "tests/api/test_rdd_flood_order.py"
