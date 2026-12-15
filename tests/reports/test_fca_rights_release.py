"""An institutional profile must match the selected release before scope is decided."""

import json
import shutil
from pathlib import Path

import pytest

import los.suite_data
from los.rules.fca_rights_scope import decision_scope
from los.suite_data import _canonical, _sha, verify_release
from tests.reports.test_fca_rights_scope import APP, CR, _determine, authority, home_fixture

ROOT = Path(__file__).resolve().parents[2]
home = pytest.fixture(name="home")(home_fixture.__wrapped__)


def bind_type(rt, root, monkeypatch, kind):
    shutil.copy2(ROOT / "suite.lock.json", root / "suite.lock.json")
    shutil.copytree(ROOT / "suite_data", root / "suite_data")
    manifest_path = root / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for name in ("config/lending.json", "projections/los.json"):
        path = root / "suite_data" / name
        data = json.loads(path.read_bytes())
        next(item for item in data["settings"] if item["key"] == "policy.native.institution_type")["rows"][0][
            "value"
        ] = kind
        raw = _canonical(data)
        path.write_bytes(raw)
        entry = next(entry for entry in manifest["core"]["files"] if entry["path"] == name)
        entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    raw = _canonical(manifest)
    manifest_path.write_bytes(raw)
    lock_path = root / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(raw))
    lock_path.write_bytes(_canonical(lock))
    verify_release(root)
    parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release").fetchone()[0]
    if rt.conn.execute("SELECT 1 FROM rdd_release WHERE bundle_id=?", (bundle,)).fetchone() is None:
        rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), parameters))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))
    monkeypatch.setattr(los.suite_data, "__file__", str(root / "src/los/suite_data.py"))


def test_selected_type_and_local_change_require_matched_evidence(home, tmp_path, monkeypatch):
    _determine(home, "AR-10", APP, "farmer_rancher_aquatic")
    authority(home, "producer")
    assert decision_scope(home, APP, CR).state == "covered"
    proposal = home.params.propose_change("institution_type", "PCA", home.clock.today(), "proposer", source="test")
    home.params.approve_change(proposal, "approver")
    assert decision_scope(home, APP, CR).state == "unknown"
    bind_type(home, tmp_path, monkeypatch, "PCA")
    assert decision_scope(home, APP, CR).state == "unknown"  # PCA scope has no modeled coverage rule.
    (tmp_path / "suite_data/projections/los.json").unlink()
    assert decision_scope(home, APP, CR).state == "unknown"


def test_missing_projection_holds_and_unbound_legacy_stays_available(home, tmp_path, monkeypatch):
    _determine(home, "AR-10", APP, "farmer_rancher_aquatic")
    authority(home, "producer")
    bind_type(home, tmp_path, monkeypatch, "ACA")
    assert decision_scope(home, APP, CR).state == "covered"
    (tmp_path / "suite_data/projections/los.json").unlink()
    assert decision_scope(home, APP, CR).state == "unknown"
    home.conn.execute("DELETE FROM rdd_binding")
    assert decision_scope(home, APP, CR).state == "covered"
