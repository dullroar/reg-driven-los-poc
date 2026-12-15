"""Matched governance settings constrain their live native consumers."""

import json
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

import los.suite_data as suite_data
from los.calendars import BD_G, BD_P, is_business_day
from los.operations.registry import call_operation
from los.retention import disposal_date
from los.workflow.decision import _find_delegation
from tests.test_rdd_retention_committee import RECORD, at, decision, setup


def _mutate(monkeypatch, key, transform):
    original = suite_data.read_los_setting

    def read(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        return transform(row) if name == key else row

    monkeypatch.setattr(suite_data, "read_los_setting", read)


def test_role_catalog_restricts_real_operation_and_missing_holds(rt, monkeypatch):
    rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("control-admin", "Admin", json.dumps(["administrator"])),
    )

    def call():
        return call_operation(rt, "control-admin", "parameters.propose", path={"name": "institution_name"})

    assert call().status == 400

    def restricted(row):
        roles = [dict(item) for item in row.value]
        next(item for item in roles if item["role"] == "administrator")["read_only"] = "Y"
        return replace(row, value=roles)

    _mutate(monkeypatch, "policy.native.role_catalog", restricted)
    assert call().status == 403
    _mutate(monkeypatch, "policy.native.role_catalog", lambda row: None)
    assert call().status == 403
    rt.conn.execute("DELETE FROM rdd_binding")
    assert call().status == 400


def test_checked_role_wide_delegation_preserves_actor_specific(rt, monkeypatch):
    rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("control-officer", "Officer", json.dumps(["loan_officer"])),
    )
    assert _find_delegation(rt, "control-officer", Decimal("200000"), 3, exceptions=False)["delegation_id"] == "DEL-LO"

    def restrict(row):
        roles = [dict(item) for item in row.value]
        next(item for item in roles if item["delegation_id"] == "DEL-LO")["max_exposure"] = "100000"
        return replace(row, value=roles)

    _mutate(monkeypatch, "policy.native.role_wide_delegations", restrict)
    assert _find_delegation(rt, "control-officer", Decimal("200000"), 3, exceptions=False) is None
    rt.conn.execute(
        "INSERT INTO delegation VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ("INDIVIDUAL", "loan_officer", "control-officer", "200000", 6, 0, "2026-01-01", "", "IC-1"),
    )
    assert (
        _find_delegation(rt, "control-officer", Decimal("200000"), 3, exceptions=False)["delegation_id"] == "INDIVIDUAL"
    )


def test_closure_changes_general_only_and_missing_source_holds(rt, monkeypatch):
    day = date(2027, 3, 3)
    assert is_business_day(day, BD_G, rt.calendars)
    _mutate(monkeypatch, "policy.native.office_closures", lambda row: replace(row, value=[{"date": day.isoformat()}]))
    assert not is_business_day(day, BD_G, rt.calendars)
    assert is_business_day(day, BD_P, rt.calendars)
    _mutate(monkeypatch, "policy.native.office_closures", lambda row: None)
    with pytest.raises(ValueError, match="closures are unavailable"):
        is_business_day(day, BD_G, rt.calendars)
    assert is_business_day(day, BD_P, rt.calendars)


def test_retention_anchor_mismatch_keeps_record(rt, monkeypatch):
    setup(rt)
    decision(rt, at(2027, 3, 3))
    assert disposal_date(rt, RECORD) == date(2034, 3, 3)

    def changed(row):
        values = [dict(item) for item in row.value]
        next(item for item in values if item["record_type"] == "credit_review_file")["runtime_anchor"] = "other"
        return replace(row, value=values)

    _mutate(monkeypatch, "policy.native.retention_class_anchors", changed)
    assert disposal_date(rt, RECORD) is None
    _mutate(monkeypatch, "policy.native.retention_class_anchors", lambda row: None)
    assert disposal_date(rt, RECORD) is None


def test_mixed_role_cannot_use_read_only_grant(rt, monkeypatch):
    rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("mixed-admin", "Mixed", json.dumps(["administrator", "loan_officer"])),
    )
    before = call_operation(rt, "mixed-admin", "parameters.propose", path={"name": "institution_name"})
    assert before.status == 400

    def restrict(row):
        values = [dict(item) for item in row.value]
        next(item for item in values if item["role"] == "administrator")["read_only"] = "Y"
        return replace(row, value=values)

    _mutate(monkeypatch, "policy.native.role_catalog", restrict)
    assert call_operation(rt, "mixed-admin", "parameters.propose", path={"name": "institution_name"}).status == 403


def test_public_role_view_uses_checked_catalog_without_new_grants(rt, monkeypatch):
    baseline = call_operation(rt, None, "system.roles")
    assert baseline.status == 200

    def restrict(row):
        values = [dict(item) for item in row.value]
        admin = next(item for item in values if item["role"] == "administrator")
        admin.update(label="Restricted administrator", read_only="Y")
        values.append(
            {"role": "invented", "label": "Invented", "description": "", "read_only": "N", "sort_order": "99"}
        )
        return replace(row, value=values)

    _mutate(monkeypatch, "policy.native.role_catalog", restrict)
    result = call_operation(rt, None, "system.roles")
    assert result.status == 200
    roles = {item["role"]: item for item in result.data["items"]}
    assert roles["administrator"]["label"] == "Restricted administrator"
    assert roles["administrator"]["read_only"] is True
    assert "invented" not in roles


def test_expired_anchor_dual_proof_rejects_unknown_or_damaged_source(rt, tmp_path, monkeypatch):
    from los.suite_data import _canonical, _sha, verified_expired_retention_anchor_snapshot
    from tests.test_rdd_retention_committee import synthetic_release

    setup(rt)
    decision(rt, at(2027, 3, 3))
    bundle = synthetic_release(rt, tmp_path, monkeypatch)
    assert verified_expired_retention_anchor_snapshot(rt.conn, rt.clock.today()) is True
    assert disposal_date(rt, RECORD) == date(2035, 3, 3)

    manifest_path = tmp_path / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for name in ("config/lending.json", "projections/los.json"):
        path = tmp_path / "suite_data" / name
        payload = json.loads(path.read_bytes())
        item = next(x for x in payload["settings"] if x["key"] == "policy.native.retention_class_anchors")
        item["rows"].append({"id": "later-unknown", "start": "2027-01-01", "end": "ongoing", "status": "unknown"})
        raw = _canonical(payload)
        path.write_bytes(raw)
        entry = next(x for x in manifest["core"]["files"] if x["path"] == name)
        entry.update(bytes=len(raw), sha256=_sha(raw))
    new_bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = new_bundle
    raw = _canonical(manifest)
    manifest_path.write_bytes(raw)
    lock_path = tmp_path / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=new_bundle, manifest_sha256=_sha(raw))
    lock_path.write_bytes(_canonical(lock))
    parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release WHERE bundle_id=?", (bundle,)).fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (new_bundle, json.dumps(lock), parameters))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (new_bundle,))
    assert verified_expired_retention_anchor_snapshot(rt.conn, rt.clock.today()) is False
    assert disposal_date(rt, RECORD) is None
    path = tmp_path / "suite_data/config/lending.json"
    path.write_bytes(path.read_bytes() + b" ")
    assert verified_expired_retention_anchor_snapshot(rt.conn, rt.clock.today()) is False


def test_synthetic_bound_governance_changes_reach_live_readers(rt, tmp_path, monkeypatch):
    from los.suite_data import _canonical, _sha, read_los_setting
    from tests.test_rdd_retention_committee import synthetic_release

    rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("bound-admin", "Admin", json.dumps(["administrator"])),
    )
    rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("bound-officer", "Officer", json.dumps(["loan_officer"])),
    )
    day = date(2027, 3, 3)
    assert is_business_day(day, BD_G, rt.calendars)
    assert _find_delegation(rt, "bound-officer", Decimal("200000"), 3, exceptions=False) is not None
    assert call_operation(rt, "bound-admin", "parameters.propose", path={"name": "institution_name"}).status == 400
    old_bundle = synthetic_release(rt, tmp_path, monkeypatch)
    manifest_path = tmp_path / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    keys = ("policy.native.role_catalog", "policy.native.role_wide_delegations", "policy.native.office_closures")
    for name in ("config/lending.json", "projections/los.json"):
        path = tmp_path / "suite_data" / name
        payload = json.loads(path.read_bytes())
        for key in keys:
            item = next(x for x in payload["settings"] if x["key"] == key)
            previous = item["rows"][0]
            previous.update(start="2026-01-01", end="2027-03-03")
            row = json.loads(json.dumps(previous))
            row.update(id=previous["id"] + "-changed", start="2027-03-03", end="ongoing")
            item["rows"] = [previous, row]
            if key.endswith("role_catalog"):
                next(x for x in row["value"] if x["role"] == "administrator")["read_only"] = "Y"
            elif key.endswith("role_wide_delegations"):
                next(x for x in row["value"] if x["delegation_id"] == "DEL-LO")["max_exposure"] = "100000"
            else:
                row["value"] = [{"date": day.isoformat()}]
        raw = _canonical(payload)
        path.write_bytes(raw)
        entry = next(x for x in manifest["core"]["files"] if x["path"] == name)
        entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    raw = _canonical(manifest)
    manifest_path.write_bytes(raw)
    lock_path = tmp_path / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(raw))
    lock_path.write_bytes(_canonical(lock))
    parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release WHERE bundle_id=?", (old_bundle,)).fetchone()[
        0
    ]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), parameters))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))
    assert is_business_day(day, BD_G, rt.calendars)
    assert _find_delegation(rt, "bound-officer", Decimal("200000"), 3, exceptions=False) is not None
    assert call_operation(rt, "bound-admin", "parameters.propose", path={"name": "institution_name"}).status == 400
    rt.clock.set(at(2027, 3, 3))
    for key in keys:
        row = read_los_setting(
            rt.conn, key, rt.clock.today(), unit="none", selector="recorded_date", value_type="table"
        )
        assert row is not None and row.bundle_id == bundle and row.row_id.endswith("-changed")
    assert not is_business_day(day, BD_G, rt.calendars)
    assert is_business_day(day, BD_P, rt.calendars)
    assert _find_delegation(rt, "bound-officer", Decimal("200000"), 3, exceptions=False) is None
    assert call_operation(rt, "bound-admin", "parameters.propose", path={"name": "institution_name"}).status == 403
