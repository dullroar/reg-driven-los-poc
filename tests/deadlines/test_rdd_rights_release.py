"""Exercise D02 through the normal reader with a re-sealed synthetic release."""

import json
import shutil
from datetime import date
from pathlib import Path

import los.deadlines.rdd_rights as rights
import los.params
import los.suite_data
from los.suite_data import _canonical, _sha, verify_release

ROOT = Path(__file__).resolve().parents[2]


def bind_modified(rt, root, monkeypatch, *, start=None, value=None):
    shutil.copy2(ROOT / "suite.lock.json", root / "suite.lock.json")
    shutil.copytree(ROOT / "suite_data", root / "suite_data")
    manifest_path = root / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for name in ("config/lending.json", "projections/los.json"):
        path = root / "suite_data" / name
        data = json.loads(path.read_bytes())
        for item in data["settings"]:
            if item["key"] in rights.KEYS:
                if start is not None:
                    item["rows"][0]["start"] = start
                if value is not None and item["key"] == rights.KEYS[0]:
                    item["rows"][0]["value"] = value
        raw = _canonical(data)
        path.write_bytes(raw)
        entry = next(entry for entry in manifest["core"]["files"] if entry["path"] == name)
        entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    manifest_raw = _canonical(manifest)
    manifest_path.write_bytes(manifest_raw)
    lock_path = root / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(manifest_raw))
    lock_path.write_bytes(_canonical(lock))
    verify_release(root)
    params = rt.conn.execute("SELECT parameters_json FROM rdd_release").fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), params))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))
    monkeypatch.setattr(los.params, "__file__", str(root / "src/los/params.py"))
    monkeypatch.setattr(los.suite_data, "__file__", str(root / "src/los/suite_data.py"))
    monkeypatch.setattr(rights, "__file__", str(root / "src/los/deadlines/rdd_rights.py"))


def test_released_adoption_boundary_changes_normal_policy(rt, tmp_path, monkeypatch):
    assert rights.policy(rt, date(2027, 3, 3)) == "active"
    bind_modified(rt, tmp_path, monkeypatch, start="2027-03-05")
    assert rights.policy(rt, date(2027, 3, 3)) == "historical"
    assert rights.policy(rt, date(2027, 3, 5)) == "active"
    (tmp_path / "suite_data/projections/los.json").unlink()
    assert rights.policy(rt, date(2027, 3, 5)) == "unknown"


def test_unrecognized_released_policy_value_fails_closed(rt, tmp_path, monkeypatch):
    bind_modified(rt, tmp_path, monkeypatch, value="suppress written notices")
    assert rights.policy(rt, date(2027, 3, 5)) == "unknown"


def test_mixed_release_results_are_not_combined(rt, monkeypatch):
    original = rights.read_los_policy_adoption
    from dataclasses import replace

    def switched(conn, key, day, **kwargs):
        selected = original(conn, key, day, **kwargs)
        return replace(selected, bundle_id="different-release") if key == rights.KEYS[1] else selected

    monkeypatch.setattr(rights, "read_los_policy_adoption", switched)
    assert rights.policy(rt, date(2027, 3, 3)) == "unknown"
