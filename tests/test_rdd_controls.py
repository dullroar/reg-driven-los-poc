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
