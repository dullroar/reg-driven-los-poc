"""D15 screen uses the authenticated dated lender rows and fails closed."""

import json
import shutil
from datetime import date
from pathlib import Path

import pytest

import los.operations.d15 as d15
import los.params
import los.suite_data
from los.suite_data import _canonical, _sha, verify_release

ROOT = Path(__file__).resolve().parents[2]
KEYS = ("lender.d15.request_proceeds_screen", "lender.d15.aggregate_credit_screen", "lender.d15.borderline_review")


def bind_modified(rt, root, monkeypatch, *, key, action):
    """Re-seal a synthetic bundle; this does not modify the installed release."""
    shutil.copy2(ROOT / "suite.lock.json", root / "suite.lock.json")
    shutil.copytree(ROOT / "suite_data", root / "suite_data")
    manifest_path = root / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for name in ("config/lending.json", "projections/los.json"):
        path = root / "suite_data" / name
        data = json.loads(path.read_bytes())
        item = next(item for item in data["settings"] if item["key"] == key)
        if action == "changed":
            item["rows"][0]["value"] = "different unsupported screen"
        elif action == "later":
            item["rows"][0]["start"] = "2027-03-05"
        else:
            raise AssertionError(action)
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
    params = rt.conn.execute("SELECT parameters_json FROM rdd_release").fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), params))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))
    monkeypatch.setattr(los.params, "__file__", str(root / "src/los/params.py"))
    monkeypatch.setattr(los.suite_data, "__file__", str(root / "src/los/suite_data.py"))
    return bundle


@pytest.mark.parametrize("key", KEYS)
@pytest.mark.parametrize("action", ("changed", "later"))
def test_d15_policy_authenticates_release_and_holds_changed_or_missing(rt, tmp_path, monkeypatch, key, action):
    day = date(2027, 3, 3)
    original = d15._policy(rt, day)
    assert set(original) == set(KEYS)
    assert len({row["bundle_id"] for row in original.values()}) == 1
    assert d15._policy(rt, date(2027, 3, 2)) is None
    bundle = bind_modified(rt, tmp_path, monkeypatch, key=key, action=action)
    assert d15._policy(rt, day) is None
    if action == "later":
        selected = d15._policy(rt, date(2027, 3, 5))
        assert selected[key]["bundle_id"] == bundle
    (tmp_path / "suite_data/projections/los.json").unlink()
    assert d15._policy(rt, date(2027, 3, 5)) is None
