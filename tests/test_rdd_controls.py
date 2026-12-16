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
from tests.workflow import test_t04_tolerance_snapshot as tolerance_cases
from tests.workflow.test_decision import drt  # noqa: F401
from tests.workflow.test_gates_g05_g07 import grt  # noqa: F401
from tests.workflow.test_t04_tolerance_snapshot import app_rt, historical_loan_estimate_app  # noqa: F401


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


def test_d19_actual_valuation_scope_transitions_without_changing_legacy(rt, monkeypatch):
    from datetime import UTC, datetime

    from los.calendars import BD_G, BD_P
    from los.deadlines.engine import REG_B, _arithmetic, copy_receipt_day, dated_reg_b_calendar, load_rules
    from los.deadlines.notice_clocks import appraisal_copy_waiting
    from los.rules.base import evaluate
    from los.rules.sources import DatabaseSource
    from los.workflow.events import Event
    from tests.rules import test_ar07

    rt.conn.execute("INSERT INTO application (id,created_at,created_by) VALUES ('CAL-APP','2027-03-01','test')")
    rt.conn.execute(
        "INSERT INTO credit_request (id,application_id,created_at,created_by) "
        "VALUES ('CAL-R','CAL-APP','2027-03-01','test')"
    )
    day = date(2027, 3, 4)
    when = datetime(2027, 3, 4, 18, tzinfo=UTC)
    trigger = Event(1, "CAL-APP", "EV-15", when, when, "test", {})
    rule = next(x for x in load_rules(rt.reference_dir) if x.spec_id == "DL-13")
    assert _arithmetic(rt, rule, trigger).due_at == date(2027, 3, 8)
    ctx = test_ar07.context()
    ctx.as_of = day
    ctx._source._facts[("collateral", "C1")]["residential_units"] = 4
    ctx._source._facts[("application", "APP1")] = {"received_at": datetime(2027, 3, 1, 18, tzinfo=UTC)}
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    ctx._source.setting = source.setting
    ctx._source.binding_status = source.binding_status
    ctx._source.matched_release = source.matched_release
    result = evaluate("AR-07", ctx, "CR1")
    assert result.details["valuation_timing_source"] == "selected"
    rt.conn.execute(
        "INSERT INTO determination (rule_id,rule_version,subject_entity,subject_id,outcome,details,evaluated_at) "
        "VALUES ('AR-07','1','credit_request','CAL-R',?,?,?)",
        (result.outcome, json.dumps(result.details), when.isoformat()),
    )
    assert dated_reg_b_calendar(rt, day, notice=True, application_id="CAL-APP") == BD_G
    assert dated_reg_b_calendar(rt, day, notice=False, application_id="CAL-APP") == BD_P
    assert _arithmetic(rt, rule, trigger).due_at == date(2027, 3, 9)
    friday = datetime(2027, 3, 5, 18, tzinfo=UTC)
    copy = Event(2, "CAL-APP", "appraisal_copy_delivered", friday, friday, "test", {"method": "in_person"})
    assert appraisal_copy_waiting(rt, "CAL-APP", rule, copy).due_at == date(2027, 3, 9)
    mail = Event(3, "CAL-APP", "appraisal_copy_delivered", friday, friday, "test", {"method": "us_mail"})
    assert copy_receipt_day(rt, mail, hpml=True) == date(2027, 3, 10)
    loan_rule = next(x for x in load_rules(rt.reference_dir) if x.spec_id == "DL-01")
    assert _arithmetic(rt, loan_rule, trigger).due_at == date(2027, 3, 9)
    original = suite_data.read_los_setting

    def changed(conn, key, selected_day, **kwargs):
        row = original(conn, key, selected_day, **kwargs)
        if key == "trid.loan_estimate_timing":
            return replace(row, value={**row.value, "application_notice_business_days": "4"})
        return row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert _arithmetic(rt, loan_rule, trigger).due_at == date(2027, 3, 10)
    monkeypatch.setattr(suite_data, "read_los_setting", original)
    _mutate(monkeypatch, "ecoa.valuation_copy_requirements", lambda row: None)
    assert dated_reg_b_calendar(rt, day, notice=True, application_id="CAL-APP") is None
    assert _arithmetic(rt, rule, trigger) is None
    assert REG_B != BD_G


def test_d23_active_inquiry_context_is_per_person_and_missing_is_logged(rt):
    from los import monitoring
    from los.errors import ControlError
    from tests.test_monitoring import mrt, requested

    database = mrt.__wrapped__(rt)
    requested(database)
    database.clock.set(at(2027, 3, 3))
    with pytest.raises(ControlError, match="channel and presence"):
        monitoring.record(database, "APP1", "P1", {"sex": "female"}, by="officer", user_roles=["loan_officer"])
    assert monitoring.access_log_of(database, "APP1")[-1].allowed is False
    monitoring.record(
        database,
        "APP1",
        "P1",
        {"sex": "female", "collection_context": {"channel": "in_person", "present": True}},
        by="officer",
        user_roles=["loan_officer"],
    )
    assert monitoring.access_log_of(database, "APP1")[-1].allowed is True


def test_electronic_send_requires_current_d04_policy_and_preserves_paper(rt, monkeypatch):
    from los.errors import ControlError
    from tests.notices import test_send

    app = test_send.app_rt.__wrapped__(rt)
    app.clock.set(test_send.at(2027, 3, 3))
    test_send.evidence_for(app, "P1")
    original = suite_data.read_los_policy_adoption

    def missing(conn, key, when, **kwargs):
        if key == "lender.d04.withdrawal_suppression":
            return suite_data.PolicyAdoption("review")
        return original(conn, key, when, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", missing)
    with pytest.raises(ControlError, match="electronic-delivery policy"):
        test_send.send(app, method="electronic")
    assert app.conn.execute("SELECT COUNT(*) FROM communication").fetchone()[0] == 0
    assert len(test_send.send(app, method="us_mail")) == 1
    monkeypatch.setattr(suite_data, "read_los_policy_adoption", original)
    assert len(test_send.send(app, method="electronic")) == 1


def test_mapr_checked_cap_changes_exact_live_quote(rt, monkeypatch):
    from types import SimpleNamespace

    from los.workflow.gates import mla_mapr_draft

    rt.conn.execute(
        "INSERT INTO document (id, created_at, created_by) VALUES (?, ?, ?)",
        ("mapr-source", rt.clock.now().isoformat(), "tester"),
    )
    terms = {
        "amount": "120000.00",
        "rate": "36.000",
        "maturity_date": "2027-04-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "123600.00",
    }
    event = SimpleNamespace(
        occurred_at=rt.clock.now(),
        recorded_at=rt.clock.now(),
        evidence_document_ids=("mapr-source",),
        payload={
            "credit_request_id": "R",
            "advance_on": "2027-03-01",
            "terms": terms,
            "document_id": "mapr-source",
            "fee_ids": [],
            "fees": [],
        },
    )
    monkeypatch.setattr(mla_mapr_draft, "events_of", lambda *args: [event])

    def quote():
        return mla_mapr_draft.assessed_quote(rt, "A", "R", {"R": terms})

    assert quote().status == "at_limit"
    original = suite_data.read_los_setting

    def cap(value):
        def read(conn, key, day, **kwargs):
            row = original(conn, key, day, **kwargs)
            return (
                (replace(row, value=Decimal(value)) if value is not None and row else None)
                if key == "mla.mapr.maximum"
                else row
            )

        monkeypatch.setattr(suite_data, "read_los_setting", read)

    cap("35")
    assert quote().status == "above"
    cap("37")
    assert quote().status == "below"
    cap(None)
    assert quote() is None


def test_escrow_statement_checked_event_date_and_missing_source(seeded_rt, monkeypatch):
    from types import SimpleNamespace

    from los.deadlines import escrow_statement
    from los.workflow.events import record_event

    rt = seeded_rt
    row = rt.conn.execute("SELECT id, application_id FROM credit_request ORDER BY id LIMIT 1").fetchone()
    request, app = row["id"], row["application_id"]
    event = record_event(
        rt,
        app,
        "escrow_account_established",
        by="tester",
        payload={"credit_request_id": request, "loan_condition": False},
    )
    monkeypatch.setattr(escrow_statement, "valid_account", lambda *args, **kwargs: True)
    monkeypatch.setattr(escrow_statement, "current", lambda *args: SimpleNamespace(outcome="covered"))
    monkeypatch.setattr(escrow_statement, "sync_task", lambda *args, **kwargs: None)

    def sync():
        escrow_statement.sync_escrow_statements(rt, app, rt.clock.now().isoformat())
        return rt.conn.execute(
            "SELECT due_at FROM deadline WHERE trigger_event_id=? AND deadline_rule_id='DL-40'", (event.event_id,)
        ).fetchone()[0]

    assert sync() == "2027-04-15"
    original = suite_data.read_los_setting

    def changed(conn, key, day, **kwargs):
        row = original(conn, key, day, **kwargs)
        return (
            replace(row, value={**row.value, "days": "30"})
            if key == "respa.initial_escrow_statement.timing" and row
            else row
        )

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert sync() == "2027-03-31"

    def missing(conn, key, day, **kwargs):
        return None if key == "respa.initial_escrow_statement.timing" else original(conn, key, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    assert sync() is None


def test_respa_fee_guard_uses_event_volume_and_direct_fca(seeded_rt, monkeypatch):
    from types import SimpleNamespace

    from los.errors import WorkflowError
    from los.workflow import respa_fee_guard

    rt = seeded_rt
    row = rt.conn.execute("SELECT id, application_id FROM credit_request ORDER BY id LIMIT 1").fetchone()
    request, app = row["id"], row["application_id"]
    party = rt.conn.execute("SELECT id FROM party LIMIT 1").fetchone()[0]
    rt.conn.execute(
        "INSERT INTO document (id, created_at, created_by) VALUES (?, ?, ?)",
        ("fee-source", rt.clock.now().isoformat(), "tester"),
    )
    proposal = {
        "document_id": "fee-source",
        "payer_party_id": party,
        "imposing_institution_id": "FCA",
        "charged_by": "lender",
        "loan_scope": "federally_related_made_by_lender",
        "statement": "hud_1",
        "charge_purpose": "preparation_or_distribution",
    }
    value = {
        "request_id": request,
        "application_id": app,
        "document_id": "fee-source",
        "event_date": "2027-03-01",
        "as_of_date": "2027-03-01",
        "limbs": [
            {
                "kind": "creditor_volume",
                "source": "reviewed",
                "maker_id": "FCA",
                "funds_this_loan": True,
                "is_creditor": True,
                "state_agency_or_instrumentality": False,
                "period_start": "2026-01-01",
                "period_end": "2026-12-31",
                "annual_period_applies_to_this_loan": True,
                "annual_residential_real_estate_loans": "1000000",
            }
        ],
    }
    original_get = rt.store.get

    def get(entity, identity, name, *args, **kwargs):
        if (entity, identity, name) == ("credit_request", request, "respa_lender_basis"):
            return SimpleNamespace(value=value, supporting_document_id="fee-source")
        if (entity, identity, name) == ("application", app, "originating_institution_id"):
            return SimpleNamespace(value="FCA")
        return original_get(entity, identity, name, *args, **kwargs)

    monkeypatch.setattr(rt.store, "get", get)
    monkeypatch.setattr(respa_fee_guard._FreshCoverage, "outcome", lambda *args: SimpleNamespace(outcome="covered"))

    def check():
        respa_fee_guard.check_proposal(rt, app, request, proposal)

    with pytest.raises(WorkflowError, match="current connection"):
        check()
    value["limbs"][0]["annual_residential_real_estate_loans"] = "1000000.01"
    with pytest.raises(WorkflowError, match="prohibited"):
        check()
    _mutate(monkeypatch, "respa.lender.annual_volume", lambda row: None)
    with pytest.raises(WorkflowError, match="current connection"):
        check()
    value["limbs"] = [
        {
            "kind": "regulated_or_insured",
            "source": "FCA charter",
            "maker_id": "FCA",
            "funds_this_loan": True,
            "federal_agency": "FCA",
            "regulated_by_federal_agency": True,
        }
    ]
    with pytest.raises(WorkflowError, match="prohibited"):
        check()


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


def test_d11_notice_due_uses_bound_benchmark_and_holds_missing(rt, monkeypatch):
    from los.deadlines.conditions import flood_notice_due_date
    from los.errors import FactError
    from los.workflow.events import record_event
    from tests.deadlines import test_conditions

    app = test_conditions.app_rt.__wrapped__(rt)
    record_event(app, "APP1", "determinations_changed", by="u1", payload={"expected_closing_date": "2027-06-30"})
    assert flood_notice_due_date(app, "APP1") == date(2027, 6, 20)
    _mutate(monkeypatch, "reference.fzd.native_notice_lead_days", lambda row: replace(row, value=12))
    assert flood_notice_due_date(app, "APP1") == date(2027, 6, 18)
    _mutate(monkeypatch, "reference.fzd.native_notice_lead_days", lambda row: None)
    with pytest.raises(FactError, match="verified flood notice benchmark"):
        flood_notice_due_date(app, "APP1")


def test_d03_combined_notice_requires_policy_and_current_message(rt, monkeypatch):
    from los.deadlines.notice_clocks import combined_counteroffer_notice
    from los.notices.render import notice_of_action_data
    from los.notices.send import send_notice
    from los.workflow.events import record_event
    from tests.notices import test_n01_n03 as n01

    app = n01.app_rt.__wrapped__(rt)
    app.clock.set(at(2027, 3, 3))
    n01.put(app, "credit_decision", n01.DECISION, "decision", "counteroffer")
    record_event(app, n01.APP, "EV-10", by="u1", payload={"decision_id": n01.DECISION, "decision": "counteroffer"})
    data = notice_of_action_data(app, n01.APP, n01.DECISION)
    ids = send_notice(
        app,
        n01.APP,
        "N-01",
        recipient_party_ids=["P1"],
        method="us_mail",
        by="u1",
        data=data,
        event_details={"decision_id": n01.DECISION, "decision": "counteroffer"},
    )
    trigger = record_event(
        app, n01.APP, "counteroffer_notified", by="u1", payload={"decision_id": n01.DECISION, "communication_ids": ids}
    )
    assert combined_counteroffer_notice(app, n01.APP, trigger) is not None
    original = suite_data.read_los_policy_adoption
    monkeypatch.setattr(
        suite_data,
        "read_los_policy_adoption",
        lambda conn, key, day, **kw: (
            suite_data.PolicyAdoption("review")
            if key == "lender.d03.combined_notice"
            else original(conn, key, day, **kw)
        ),
    )
    assert combined_counteroffer_notice(app, n01.APP, trigger) is None

    def changed(conn, key, day, **kw):
        row = original(conn, key, day, **kw)
        return (
            replace(row, selected=replace(row.selected, value="different"))
            if key == "lender.d03.combined_notice"
            else row
        )

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", changed)
    assert combined_counteroffer_notice(app, n01.APP, trigger) is None


def test_d18_score_send_checks_timing_before_selecting_recipients(rt, monkeypatch):
    from los.errors import ControlError
    from los.services import disclosures

    class ReachedRecipients(Exception):
        pass

    def reached(*args, **kwargs):
        raise ReachedRecipients

    monkeypatch.setattr(disclosures, "score_notice_context", reached)
    kwargs = dict(
        by="u1",
        method="us_mail",
        credit_request_id=None,
        recipient_party_id=None,
        joint_recipient_party_id=None,
        sent_at=at(2027, 3, 3),
    )
    with pytest.raises(ReachedRecipients):
        disclosures._send_score_notice(rt, "APP1", "N-13", **kwargs)
    original = suite_data.read_los_setting
    monkeypatch.setattr(
        suite_data,
        "read_los_setting",
        lambda conn, key, day, **kw: (
            None if key == "fcra.risk_pricing.notice_timing" else original(conn, key, day, **kw)
        ),
    )
    with pytest.raises(ControlError, match="timing needs review"):
        disclosures._send_score_notice(rt, "APP1", "N-13", **kwargs)

    def changed(conn, key, day, **kw):
        row = original(conn, key, day, **kw)
        return (
            replace(row, value={**row.value, "earliest": "unknown"})
            if key == "fcra.risk_pricing.notice_timing"
            else row
        )

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    with pytest.raises(ControlError, match="timing needs review"):
        disclosures._send_score_notice(rt, "APP1", "N-13", **kwargs)


def test_d22_stock_issue_holds_without_prior_holdings_and_keeps_legacy(rt, monkeypatch):
    from los.errors import ControlError
    from los.notices import content
    from los.services import pricing
    from tests.notices import test_n04_n11

    app = test_n04_n11.app_rt.__wrapped__(rt)
    assert content.n04_data(app, "APP1", "CR1")
    app.clock.set(at(2027, 3, 3))
    test_n04_n11.put(app, "stock_purchase", "SP1", "amount", Decimal("1001.00"))
    result = pricing.assess_current_eir(app, "CR1")
    assert result.status == "review" and "Prior stock holdings" in result.reason
    assert len(result.local_stock) == 1 and result.local_stock[0].source_id == "SP1"
    with pytest.raises(ControlError, match="Prior stock holdings"):
        content.n04_data(app, "APP1", "CR1")
    original = suite_data.read_los_policy_adoption
    monkeypatch.setattr(
        suite_data,
        "read_los_policy_adoption",
        lambda conn, key, when, **kw: (
            suite_data.PolicyAdoption("review")
            if key == "lender.d22.old_new_stock"
            else original(conn, key, when, **kw)
        ),
    )
    assert "D22" in pricing.assess_current_eir(app, "CR1").reason


def test_d22_group_shares_exact_cents_and_nonstock_remains_separate(rt):
    from los.errors import FactError
    from los.services.closing_groups import group_cost_shares, record_group
    from tests.services.test_a13_shared_eir import shared_closing_group_loans

    rt.clock.set(at(2027, 3, 3))
    app, borrower, first, second, outside = shared_closing_group_loans.__wrapped__(rt)
    members = [
        {"credit_request_id": first, "stock_requirement": "required", "stock_evidence": "synthetic"},
        {"credit_request_id": second, "stock_requirement": "required", "stock_evidence": "synthetic"},
    ]
    cost = {"kind": "stock", "amount": "1.01", "description": "new stock", "source_reference": "synthetic"}
    kwargs = dict(
        borrower_party_id=borrower,
        closing_date=date(2027, 6, 1),
        closing_evidence="synthetic",
        members=members,
        by="u1",
    )
    with pytest.raises(FactError, match="reconcile exactly"):
        record_group(rt, app, costs=[{**cost, "shares": {first: "0.25", second: "0.75"}}], **kwargs)
    record_group(rt, app, costs=[cost], **kwargs)
    left, right = group_cost_shares(rt, first), group_cost_shares(rt, second)
    assert left.status == right.status == "resolved"
    assert sum((left.shares[0].amount, right.shares[0].amount)) == Decimal("1.01")
    assert group_cost_shares(rt, outside).status == "not_grouped"


def test_d22_group_does_not_infer_stock_from_static_seed_parameters(rt):
    from los.errors import FactError
    from los.services.closing_groups import group_cost_shares, record_group
    from tests.services.test_a13_shared_eir import shared_closing_group_loans

    rt.clock.set(at(2027, 3, 3))
    app, borrower, first, second, _ = shared_closing_group_loans.__wrapped__(rt)
    assert rt.params.get("stock_requirement_pct", rt.clock.today()) is not None
    assert rt.params.get("stock_requirement_cap", rt.clock.today()) is not None
    with pytest.raises(FactError, match="Stock requirement evidence"):
        record_group(
            rt,
            app,
            borrower_party_id=borrower,
            closing_date=date(2027, 6, 1),
            closing_evidence="Synthetic closing evidence",
            members=[
                {"credit_request_id": first, "stock_requirement": "required"},
                {"credit_request_id": second, "stock_requirement": "not_required", "stock_evidence": "Recorded"},
            ],
            costs=[{"kind": "stock", "amount": "1.00", "description": "Fictional stock", "source_reference": "Demo"}],
            by="u1",
        )
    assert group_cost_shares(rt, first).status == "not_grouped"


def test_d22_zero_new_purchase_does_not_prove_prior_holdings(rt):
    from los.services import pricing
    from los.services.closing_groups import group_cost_shares, record_group
    from tests.services.test_a13_shared_eir import TERMS, shared_closing_group_loans

    rt.clock.set(at(2027, 3, 3))
    app, borrower, first, second, _ = shared_closing_group_loans.__wrapped__(rt)
    record_group(
        rt,
        app,
        borrower_party_id=borrower,
        closing_date=date(2027, 6, 1),
        closing_evidence="synthetic",
        by="u1",
        members=[
            {"credit_request_id": first, "stock_requirement": "required", "stock_evidence": "synthetic"},
            {"credit_request_id": second, "stock_requirement": "not_required", "stock_evidence": "synthetic"},
        ],
        costs=[{"kind": "stock", "amount": "1.01", "description": "new stock", "source_reference": "synthetic"}],
    )
    assert group_cost_shares(rt, second).shares == ()
    pricing.price(rt, second, TERMS, by="u1")
    result = pricing.assess_current_eir(rt, second)
    assert result.status == "review" and "Prior stock holdings" in result.reason


def test_d22_active_nonstock_pricing_remains_available(rt):
    from los.services import pricing
    from tests.services.test_pricing import TERMS, USER, loan

    rt.clock.set(at(2027, 3, 3))
    _, request = loan(rt, "agricultural")
    pricing.add_fee(
        rt,
        request,
        {"fee_type": "origination", "amount": "100.00", "paid_to_category": "creditor", "paid_by": "applicant"},
        by=USER,
    )
    pricing.price(rt, request, TERMS, by=USER)
    result = pricing.assess_current_eir(rt, request)
    assert result.status == "current" and result.local_stock == ()
    assert result.local_origination[0].amount == Decimal("100.00")


def test_d13_reporter_scope_changes_actual_year_job(rt, monkeypatch):
    from los.services import daily
    from tests.services.test_d13_setting import _events, _setup

    _setup(rt)
    original = daily.read_los_policy_adoption

    def missing(conn, key, day, **kwargs):
        return (
            suite_data.PolicyAdoption("review")
            if key == "lender.d13.reporter_scope"
            else original(conn, key, day, **kwargs)
        )

    monkeypatch.setattr(daily, "read_los_policy_adoption", missing)
    assert daily.run_daily(rt).hmda_year_policy_review == 1
    assert not _events(rt)
    monkeypatch.setattr(daily, "read_los_policy_adoption", original)
    assert daily.run_daily(rt).hmda_year_policy_review == 0
    assert len(_events(rt)) == 1
    assert daily.run_daily(rt).hmda_year_policy_review == 0
    assert len(_events(rt)) == 1


def test_d14_policy_distinguishes_action_and_correction_dates(rt, monkeypatch):
    from los.operations import originators
    from tests.test_rdd_retention_committee import at

    rt.clock.set(at(2027, 3, 3))
    assert originators._correction_policy(rt, date(2027, 3, 1))
    assert originators._correction_policy(rt, date(2027, 3, 3))
    original = originators.read_los_policy_adoption

    def missing(conn, key, day, **kwargs):
        return (
            suite_data.PolicyAdoption("review")
            if key == "lender.d14.independent_correction"
            else original(conn, key, day, **kwargs)
        )

    monkeypatch.setattr(originators, "read_los_policy_adoption", missing)
    assert not originators._correction_policy(rt, date(2027, 3, 1))


def test_d01_worklist_records_target_and_scoped_dispatch_without_changing_legal_clock(rt, monkeypatch):
    from los.notices.render import notice_of_action_data
    from los.notices.send import send_notice
    from los.reports.worklists import work_lists
    from los.workflow.events import record_event
    from tests.notices import test_n01_n03 as n01

    rt.clock.set(at(2027, 3, 3))
    app = n01.app_rt.__wrapped__(rt)
    app.store.set("application", n01.APP, "status", "underwriting", source="system_derived", collected_by="u1")
    n01.put(app, "application", n01.APP, "assigned_csr_user_id", "u1")
    record_event(app, n01.APP, "EV-04", by="u1")
    app.clock.set(at(2027, 3, 5))
    n01.put(app, "credit_decision", n01.DECISION, "decision", "counteroffer")
    record_event(app, n01.APP, "EV-10", by="u1", payload={"decision_id": n01.DECISION, "decision": "counteroffer"})
    app.clock.set(at(2027, 3, 6))
    data = notice_of_action_data(app, n01.APP, n01.DECISION)
    send_notice(
        app,
        n01.APP,
        "N-01",
        recipient_party_ids=["P1"],
        method="us_mail",
        by="u1",
        data=data,
        event_details={"decision_id": n01.DECISION, "decision": "counteroffer"},
    )

    def status():
        rows = work_lists(app, {"user_id": "u1", "roles": ["customer_service_rep"], "party_id": None})[0]["rows"]
        return next(row["prompt_notice_control"] for row in rows if row["application_id"] == n01.APP)

    result = status()
    assert result["decision_target"] == "met" and result["outer_control"] == "met"
    assert result["target_due"] == "2027-03-18" and result["outer_due"] == "2027-04-02"
    assert result["dispatch"] == "escalate"
    record_event(app, n01.APP, "committee_decision_made", by="u1", payload={"upheld": True})
    assert status()["committee_dispatch"] == "review_unlinked_notice"
    original = suite_data.read_los_policy_adoption

    def changed(conn, key, day, **kw):
        row = original(conn, key, day, **kw)
        return (
            replace(row, selected=replace(row.selected, value=1)) if key == "lender.d01.decision_target_days" else row
        )

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", changed)
    assert status()["decision_target"] == "late"
    monkeypatch.setattr(
        suite_data,
        "read_los_policy_adoption",
        lambda conn, key, day, **kw: (
            suite_data.PolicyAdoption("review")
            if key == "lender.d01.outer_control_days"
            else original(conn, key, day, **kw)
        ),
    )
    assert status()["decision_target"] == "review"


def test_hmda_demo_identity_requires_explicit_draft_profile(rt):
    from los.reports.hmda_transmittal import profile

    normal = profile(rt, "2027")
    assert "lei" not in normal
    draft = profile(rt, "2027", include_demo_identity=True)
    assert draft["lei"] == "DEMO00FARMCREDIT0000"
    assert all(value and value != "Unknown" for value in draft.values())
    unavailable = {
        "contact_name",
        "contact_phone",
        "contact_email",
        "contact_street",
        "contact_city",
        "contact_state",
        "contact_zip",
        "federal_agency",
    }
    assert unavailable.isdisjoint(normal) and unavailable.isdisjoint(draft)


def test_checked_institution_name_reaches_notice_about_and_hmda(rt, monkeypatch):
    from los.errors import ControlError
    from los.notices.render import _creditor_name
    from los.reports.hmda_transmittal import profile
    from los.services import institution

    rt.clock.set(at(2027, 3, 3))
    assert _creditor_name(rt) == "Demonstration Farm Credit, ACA"
    amended_name = "Updated Demonstration Farm Credit, ACA"
    change = rt.params.propose_change("institution_name", amended_name, rt.clock.today(), "proposer", source="Demo")
    rt.params.approve_change(change, "approver")
    assert _creditor_name(rt) == amended_name
    assert call_operation(rt, None, "system.about").data["institution_name"] == amended_name
    assert profile(rt, "2027")["institution_name"] == amended_name

    monkeypatch.setattr(institution, "read_los_setting", lambda *args, **kwargs: None)
    with pytest.raises(ControlError, match="institution_name"):
        _creditor_name(rt)
    assert call_operation(rt, None, "system.about").data["institution_name"] == ""
    assert "institution_name" not in profile(rt, "2027")


def test_notice_address_uses_native_parameter_even_with_demo_identity(rt):
    from los.errors import ControlError
    from los.notices.render import _param

    rt.clock.set(at(2027, 3, 3))
    demo = suite_data.read_los_setting(
        rt.conn,
        "policy.native.institution_address",
        rt.clock.today(),
        unit="none",
        selector="effective_date",
        value_type="text",
    )
    assert demo and demo.authority_class == "synthetic_demo_profile"
    address = "100 Example Road, Sampletown, ST 00000"
    rt.conn.execute("UPDATE parameter SET value=? WHERE parameter='institution_address'", (address,))
    assert address != demo.value
    assert _param(rt, "institution_address") == address
    rt.conn.execute("DELETE FROM parameter WHERE parameter='institution_address'")
    with pytest.raises(ControlError, match="institution_address"):
        _param(rt, "institution_address")


@pytest.mark.parametrize(
    ("key", "field", "alternate"),
    [
        ("policy.native.credit_bureau_address", "cra_address", "8 Example Road, Sampletown, ST 00000"),
        ("policy.native.credit_bureau_phone", "cra_phone", "515-555-0199"),
    ],
)
def test_fictional_bureau_contact_requires_a_checked_demo_value(rt, monkeypatch, key, field, alternate):
    from los.errors import FactError
    from tests.services.test_credit_bureau import applicant, counts, pull, values

    rt.clock.set(at(2027, 3, 3))
    app, party = applicant(rt)
    selected = suite_data.read_los_setting(
        rt.conn, key, rt.clock.today(), unit="none", selector="effective_date", value_type="text"
    )
    assert selected and selected.authority_class == "synthetic_demo_profile"
    report = pull(rt, party, app)
    assert values(rt, "credit_report", report.credit_report_id)[field] == selected.value

    _mutate(monkeypatch, key, lambda row: replace(row, value=alternate))
    changed = pull(rt, party, app)
    assert values(rt, "credit_report", changed.credit_report_id)[field] == alternate
    before = counts(rt)
    _mutate(monkeypatch, key, lambda row: None)
    with pytest.raises(FactError, match="no verified dated value"):
        pull(rt, party, app)
    assert counts(rt) == before


def test_d20_unresolved_native_scope_keeps_the_auditor_independent():
    from los.review.contract import (
        ROOT,
        ResponseError,
        canonical,
        decision_digest,
        input_digest,
        loads,
        validate_response,
    )

    pair = loads((ROOT / "suite_data/vectors/exchange-1.1.json").read_bytes())["examiner"]
    request, response = pair["request"], pair["response"]
    lock = json.loads((ROOT / "suite.lock.json").read_bytes())
    for side in (request, response):
        side["bundle_digest"], side["config_digest"] = lock["bundle_id"], lock["config_sha256"]
    request["input_digest"] = response["input_digest"] = input_digest(request)
    ybs = next(domain for domain in response["domains"] if domain["domain"] == "ybs")

    def check():
        response["decision_digest"] = decision_digest(response)
        return validate_response(
            canonical(response), request, expected_bundle=lock["bundle_id"], expected_config=lock["config_sha256"]
        )

    assert check()["auditor"] == {"state": "not_run"}
    assert ybs["state"] == "not_run" and ybs["comparison"] == "not_run"
    response["auditor"]["state"] = "satisfied"
    with pytest.raises(ResponseError):
        check()
    response["auditor"]["state"] = "not_run"
    ybs.update(state="unavailable", reason="restricted")
    assert check()["domains"] == response["domains"]
    ybs.update(state="satisfied", coverage="triggered", comparison="match")
    with pytest.raises(ResponseError):
        check()


def test_d01_same_day_dispatch_and_missing_legal_parameter_hold(rt, monkeypatch):
    from los.deadlines.engine import load_rules
    from los.deadlines.notice_clocks import decision_notice_due
    from los.notices.render import notice_of_action_data
    from los.notices.send import send_notice
    from los.reports.worklists import work_lists
    from los.workflow.events import record_event
    from tests.notices import test_n01_n03 as n01

    rt.clock.set(at(2027, 3, 3))
    app = n01.app_rt.__wrapped__(rt)
    app.store.set("application", n01.APP, "status", "underwriting", source="system_derived", collected_by="u1")
    n01.put(app, "application", n01.APP, "assigned_csr_user_id", "u1")
    record_event(app, n01.APP, "EV-04", by="u1")
    n01.put(app, "credit_decision", n01.DECISION, "decision", "counteroffer")
    decision = record_event(
        app, n01.APP, "EV-10", by="u1", payload={"decision_id": n01.DECISION, "decision": "counteroffer"}
    )
    data = notice_of_action_data(app, n01.APP, n01.DECISION)
    send_notice(
        app,
        n01.APP,
        "N-01",
        recipient_party_ids=["P1"],
        method="us_mail",
        by="u1",
        data=data,
        event_details={"decision_id": n01.DECISION, "decision": "counteroffer"},
    )
    row = work_lists(app, {"user_id": "u1", "roles": ["customer_service_rep"], "party_id": None})[0]["rows"][0]
    assert row["prompt_notice_control"]["dispatch"] == "same_day"
    rule = next(rule for rule in load_rules(app.reference_dir) if rule.spec_id == "DL-18")
    assert decision_notice_due(app, n01.APP, rule, decision) is not None
    _mutate(monkeypatch, "policy.native.prompt_decision_notice_days", lambda row: None)
    assert decision_notice_due(app, n01.APP, rule, decision) is None
    assert (
        work_lists(app, {"user_id": "u1", "roles": ["customer_service_rep"], "party_id": None})[0]["rows"][0][
            "prompt_notice_control"
        ]["dispatch"]
        == "same_day"
    )


def test_d17_review_preserves_history_and_names_independent_gaps(seeded_rt, monkeypatch):
    from los.rules.base import RuleContext
    from los.rules.sources import DatabaseSource
    from los.services.atr import _d17_review

    rt = seeded_rt
    request = rt.conn.execute("SELECT id FROM credit_request ORDER BY id LIMIT 1").fetchone()[0]
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    calculation = {"residual_income": "1", "debt_components": []}
    before = RuleContext(source, date(2027, 3, 1))
    assert _d17_review(before, request, calculation, {"status": "not_provided"}, set())["status"] == "before_adoption"
    active = RuleContext(source, date(2027, 3, 3))
    result = _d17_review(active, request, calculation, {"status": "not_provided"}, set())
    assert result["reviews"] == ["d17_tradeline_reconciliation_review"]
    assert result["dti_tolerance_row"] and result["residual_tolerance_row"]
    negative = _d17_review(active, request, {**calculation, "residual_income": "0"}, {"status": "not_provided"}, set())
    assert "d17_independent_second_review" in negative["reviews"]
    original_fact = source.fact

    def penalty(entity, identity, attribute):
        if (entity, identity, attribute) == ("credit_request", request, "prepayment_penalty_months"):
            return 1, "test:penalty"
        return original_fact(entity, identity, attribute)

    monkeypatch.setattr(source, "fact", penalty)
    assert (
        "d17_prepayment_penalty_review"
        in _d17_review(active, request, calculation, {"status": "not_provided"}, set())["reviews"]
    )
    original = suite_data.read_los_setting

    def missing(conn, key, day, **kwargs):
        return (
            None if key == "reference.atr.native_dti_agreement_tolerance_points" else original(conn, key, day, **kwargs)
        )

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    assert (
        "d17_reconciliation_tolerance_unavailable"
        in _d17_review(active, request, calculation, {"status": "not_provided"}, set())["reviews"]
    )


def test_d08_real_revision_binds_policy_and_preserves_original(rt, monkeypatch):
    import los.operations.documents  # noqa: F401 - register the document link event
    from los.errors import FactError
    from los.services import valuation
    from los.services.facts import create_row, record_facts
    from los.workflow.events import events_of, record_event
    from tests.services.test_valuation import CONFIRMED, collateral

    rt.clock.set(at(2027, 3, 3))
    app, collateral_id = collateral(rt)
    rt.conn.execute(
        "INSERT INTO app_user (user_id,display_name,roles,party_id) "
        "VALUES ('eval','Evaluator','[\"appraiser\"]','eval-party')"
    )
    valuation_id = valuation.order_valuation(rt, collateral_id, by="u1", evaluator_party_id="eval-party")
    initial = {
        "valuation_kind": "appraisal",
        "value": "80000.00",
        "value_basis": "as_is",
        "effective_date": date(2027, 3, 1),
        "report_date": date(2027, 3, 3),
        "approaches_used": ["sales_comparison"],
        **CONFIRMED,
    }
    valuation.complete_valuation(rt, valuation_id, initial, by="eval")
    (original,) = events_of(rt, app, "EV-08")
    assert original.payload["d08_policy"]["board_record"] == "BRD-2026-CEV-01"
    assert original.payload["d08_policy"]["bank_approval"] == "review"
    document = create_row(rt, "document", by="u1")
    record_facts(
        rt,
        "document",
        document,
        {
            "document_type": "appraisal_report",
            "source": "synthetic",
            "hash": "synthetic-hash",
            "received_or_generated_at": rt.clock.now(),
        },
        by="u1",
        source="staff_observed",
    )
    record_event(rt, app, "application_document_recorded", by="u1", payload={"document_id": document})
    revision = {**initial, "value": "81000.00"}
    original_read = suite_data.read_los_policy_adoption

    def missing(conn, key, day, **kw):
        return (
            suite_data.PolicyAdoption("review")
            if key == "lender.d08.material_review"
            else original_read(conn, key, day, **kw)
        )

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", missing)
    with pytest.raises(FactError, match="valuation policy"):
        valuation.revise_valuation(
            rt,
            valuation_id,
            revision,
            by="eval",
            predecessor_event_id=original.event_id,
            document_id=document,
            reason="synthetic correction",
        )
    assert len(events_of(rt, app, "EV-08")) == 1

    def changed(conn, key, day, **kw):
        row = original_read(conn, key, day, **kw)
        return (
            replace(row, selected=replace(row.selected, value="different"))
            if key == "lender.d08.material_review"
            else row
        )

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", changed)
    with pytest.raises(FactError, match="valuation policy"):
        valuation.revise_valuation(
            rt,
            valuation_id,
            revision,
            by="eval",
            predecessor_event_id=original.event_id,
            document_id=document,
            reason="synthetic correction",
        )
    monkeypatch.setattr(suite_data, "read_los_policy_adoption", original_read)
    with pytest.raises(FactError, match="dates need review"):
        valuation.revise_valuation(
            rt,
            valuation_id,
            {**revision, "report_date": date(2027, 3, 4)},
            by="eval",
            predecessor_event_id=original.event_id,
            document_id=document,
            reason="synthetic correction",
        )
    assert len(events_of(rt, app, "EV-08")) == 1
    (new_id,) = valuation.revise_valuation(
        rt,
        valuation_id,
        revision,
        by="eval",
        predecessor_event_id=original.event_id,
        document_id=document,
        reason="synthetic correction",
    )
    row = rt.conn.execute(
        "SELECT predecessor_event_id, materiality, facts_json FROM valuation_version WHERE event_id=?", (new_id,)
    ).fetchone()
    assert row["predecessor_event_id"] == original.event_id and row["materiality"] == "material"
    prior = rt.conn.execute(
        "SELECT facts_json FROM valuation_version WHERE event_id=?", (original.event_id,)
    ).fetchone()
    assert json.loads(prior[0])["value"] == "80000.00"
    assert json.loads(row["facts_json"])["value"] == "81000.00"


def test_matched_2026_hpml_published_appraisal_and_national_baseline(rt):
    from los.rules.ar05_hpml import _appraisal_exemption, _threshold
    from los.rules.base import RuleContext
    from los.rules.sources import DatabaseSource
    from tests.rules.test_mortgage_policy_rdd import hpml_context, matched
    from tests.workflow.test_gates_g05_g07 import _fact, _row

    rt.clock.set(at(2027, 3, 3))
    day = date(2026, 10, 7)
    appraisal = matched(hpml_context(day), rt)
    appraisal._source._facts[("credit_request", "CR1")]["requested_amount"] = Decimal("34200")
    assert _appraisal_exemption(appraisal, "CR1", "C1", day) == "small_loan"
    row = next(r for r in appraisal.setting_reads if r.key == "hpml.appraisal.small_loan_exemption")
    assert row.row_id == "hpml-appraisal-2026" and row.value == Decimal("34200")
    assert row.source and row.start == "2026-01-01" and row.end == "2027-01-01"
    _row(rt, "application", "BASE-APP")
    _row(rt, "credit_request", "BASE-REQUEST", application_id="BASE-APP")
    _fact(rt, "credit_request", "BASE-REQUEST", "requested_amount", Decimal("832750"))
    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), day)
    assert _threshold(ctx, "BASE-REQUEST", True, day, "BASE-COLLATERAL", "BASE-PRICE")[0] == Decimal("1.5")
    assert ctx.national_baseline_status("conforming_limit.2026.baseline_1_unit", day) == "matched"
    receipt = next(r for r in ctx.parameter_reads if r["name"] == "conforming_limit.2026.baseline_1_unit")
    assert receipt["as_of"] == day.isoformat()
    from los.params import release_evidence

    _, status, evidence = release_evidence(rt.conn, [receipt])
    assert status == "matched" and evidence[0]["release"]["value"] == "832750.00"
    assert evidence[0]["release"]["source"]


def test_g05_small_loan_checked_actual_date_and_changed_source(grt, monkeypatch):  # noqa: F811
    from los.rules import determinations
    from los.rules.engine import run_rules
    from los.workflow.gates.g05_g07 import _hpml_appraisal_blockers
    from los.workflow.terms import record_terms
    from tests.workflow.test_gates_g05_g07 import APP, REQUEST, TERMS, _fact

    rt = grt
    day = rt.clock.today()
    _fact(rt, "credit_request", REQUEST, "requested_amount", Decimal("30000"))
    _fact(rt, "credit_request", REQUEST, "expected_closing_date", day)
    price = f"PT-HPML-{REQUEST}"
    apor = rt.store.get("pricing_terms", price, "apor").value
    _fact(rt, "pricing_terms", price, "apr", apor + Decimal("1.5"), source="system_derived")
    _fact(rt, "pricing_terms", price, "rate_spread", Decimal("1.5"), source="system_derived")
    record_terms(rt, REQUEST, "executed", {**TERMS, "amount": "30000.00"}, by="u-closer")
    run_rules(rt, APP, only=("AR-05", REQUEST))
    actual = determinations.current(rt.conn, "AR-05", REQUEST)
    assert actual.outcome == "hpml" and actual.details["appraisal_exemption"] == "small_loan"

    def codes():
        return {item.code for item in _hpml_appraisal_blockers(rt, APP, day, rt.clock.now())}

    assert "G05_HPML_PRINCIPAL_REVIEW" not in codes()
    assert "G05_HPML_DUTY_UNVERIFIED" not in codes()
    original = suite_data.read_los_setting

    def altered(value):
        def read(conn, key, as_of, **kwargs):
            row = original(conn, key, as_of, **kwargs)
            return (
                (replace(row, value=value) if row and value is not None else None)
                if key == "hpml.appraisal.small_loan_exemption"
                else row
            )

        monkeypatch.setattr(suite_data, "read_los_setting", read)

    altered(Decimal("29999"))
    assert "G05_HPML_DUTY_UNVERIFIED" in codes()
    assert "G05_HPML_PRINCIPAL_REVIEW" not in codes()
    altered(None)
    assert "G05_HPML_DUTY_UNVERIFIED" in codes()


def test_d05_empty_scoped_peer_roster_requires_signoff(grt):  # noqa: F811
    from los.services.facts import record_facts
    from los.workflow.events import record_event
    from los.workflow.gates.g05_g07 import _territory_review_blocker
    from tests.workflow.test_gates_g05_g07 import APP, REQUEST, _determine, _fact, _row

    rt = grt
    _row(rt, "document", "D05-SEARCH")
    record_event(rt, APP, "application_document_recorded", by="setup", payload={"document_id": "D05-SEARCH"})
    rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES ('d05-reviewer', 'Reviewer', '[\"compliance\"]')"
    )
    _fact(rt, "credit_request", REQUEST, "product_id", "term_real_estate")
    _determine(rt, "AR-12", APP, "concurrence_required", operations_counties=["19153"], record_on_file=True)
    review = {
        "application_id": APP,
        "credit_request_id": REQUEST,
        "borrower_party_id": "P1",
        "credit_form": "closed_end",
        "product_id": "term_real_estate",
        "counties": ["19153"],
        "institution_ids": [],
        "institutions_complete": True,
        "reviewed_by": "d05-reviewer",
        "reviewed_at": "2027-02-28T12:00:00+00:00",
        "concurrences": {},
    }
    record_facts(
        rt,
        "application",
        APP,
        {"territory_review": review},
        by="d05-reviewer",
        source="document",
        supporting_document_id="D05-SEARCH",
    )
    result = _territory_review_blocker(rt, APP, rt.clock.today())
    assert result and result.code == "G05_TERRITORY_NO_PEER_SIGNOFF_REVIEW"
    assert "independent" in result.text


def test_d15_current_and_recorded_approval_boundary(grt, monkeypatch):  # noqa: F811
    from los.workflow.events import record_event
    from los.workflow.gates import g05_g07
    from los.workflow.gates.g01_g04 import ar11_scope_blockers
    from tests.workflow.test_gates_g05_g07 import APP, REQUEST, _determine, _fact, _row

    rt = grt
    _determine(rt, "AR-11", APP, "part_time", purpose_allocation_ids_outside_scope=[])
    fact = rt.store.get("credit_request", REQUEST, "requested_amount")
    rt.conn.execute(
        "UPDATE determination SET facts_read=? WHERE rule_id='AR-11' AND superseded_at IS NULL",
        (json.dumps({f"credit_request:{REQUEST}:requested_amount": str(fact.fact_id)}),),
    )
    _row(rt, "credit_decision", "D15-APPROVAL", application_id=APP)
    rt.store.set(
        "credit_decision", "D15-APPROVAL", "decision", "approve", source="staff_observed", collected_by="u-appr"
    )
    rt.store.set(
        "credit_decision", "D15-APPROVAL", "decided_at", rt.clock.now(), source="staff_observed", collected_by="u-appr"
    )
    record_event(
        rt,
        APP,
        "EV-10",
        by="u-appr",
        payload={
            "decision_id": "D15-APPROVAL",
            "decision": "approve",
            "state": "approved",
            "approved_request_ids": [REQUEST],
        },
    )
    assert g05_g07._current_approval_day(rt, APP, [REQUEST]) == date(2027, 3, 1)
    rt.clock.advance(days=8)

    def d15_codes(day):
        return {b.code for b in ar11_scope_blockers(rt, APP, "G05", as_of=day) if "_D15_" in b.code}

    assert d15_codes(g05_g07._current_approval_day(rt, APP, [REQUEST])) == set()
    assert d15_codes(rt.clock.today()) == {"G05_D15_SECOND_APPROVAL_REVIEW", "G05_D15_STRESS_WORKSHEET_REVIEW"}
    assert {b.code for b in ar11_scope_blockers(rt, APP, "G03") if "_D15_" in b.code} == {
        "G03_D15_SECOND_APPROVAL_REVIEW",
        "G03_D15_STRESS_WORKSHEET_REVIEW",
    }
    with monkeypatch.context() as patch:
        patch.setattr(g05_g07, "events_of", lambda *args: [])
        assert g05_g07._current_approval_day(rt, APP, [REQUEST]) is None
        assert d15_codes(rt.clock.today())
    from los.workflow.terms import record_terms
    from tests.workflow.test_gates_g05_g07 import TERMS

    record_terms(rt, REQUEST, "executed", {**TERMS, "amount": "400001.00"}, by="u-closer")
    assert g05_g07._current_approval_day(rt, APP, [REQUEST]) is None
    record_terms(rt, REQUEST, "executed", TERMS, by="u-closer")
    assert g05_g07._current_approval_day(rt, APP, [REQUEST]) == date(2027, 3, 1)
    _fact(rt, "credit_request", REQUEST, "requested_amount", Decimal("400001"))
    assert g05_g07._current_approval_day(rt, APP, [REQUEST]) is None
    assert d15_codes(rt.clock.today())


def test_trid_receipt_clock_tracks_checked_source_and_missing_holds(rt, monkeypatch):
    from los.deadlines.engine import TRID_CLOCK_REVIEW, deadlines_of, sync
    from los.workflow.events import record_event

    app = "TRID-CHECKED"
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (app, rt.clock.now().isoformat())
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, evaluated_at)"
        " VALUES ('AR-04', '1', 'application', ?, 'covered', ?)",
        (app, rt.clock.now().isoformat()),
    )
    record_event(rt, app, "EV-14", by="u1", occurred_at=at(2027, 3, 9))

    def row():
        return next(item for item in deadlines_of(rt, app) if item.deadline_rule_id == "DL-05")

    assert row().due_at == date(2027, 3, 12)
    original = suite_data.read_los_setting

    def changed(conn, key, day, **kwargs):
        value = original(conn, key, day, **kwargs)
        if key == "deadline.dl_05.row_6" and value is not None:
            return replace(value, value={**value.value, "clock": "4 business days"})
        return value

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    sync(rt, app)
    assert row().due_at == date(2027, 3, 13)

    def missing(conn, key, day, **kwargs):
        return None if key == "deadline.dl_05.row_6" else original(conn, key, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    sync(rt, app)
    assert row().status == "open"
    assert row().due_at is None
    assert row().note == TRID_CLOCK_REVIEW
    from los.workflow.gates.g05_g07 import consummation_gate

    result = consummation_gate(rt, app, consummation_date=date(2027, 3, 15))
    assert "DL-05_SOURCE_REVIEW" in {blocker.code for blocker in result.blockers}


def test_fictional_bureau_uses_bound_range_and_model_before_writing(rt, monkeypatch):
    from los.errors import FactError
    from los.suite_data import read_los_setting
    from tests.services.test_credit_bureau import applicant, counts, pull, values

    rt.clock.set(at(2027, 3, 3))
    app, party = applicant(rt, "000-00-0720")
    changes = {"credit_bureau_score_min": "400", "credit_bureau_score_max": "700", "credit_bureau_score_version": "2.0"}
    for name, value in changes.items():
        change = rt.params.propose_change(name, value, rt.clock.today(), "proposer", source="Fictional simulation")
        rt.params.approve_change(change, "approver")
    result = pull(rt, party, app)
    score = values(rt, "credit_score", result.credit_score_id)
    assert (score["score"], score["range_low"], score["range_high"], score["model_version"]) == (518, 400, 700, "2.0")
    before = counts(rt)
    for name in changes:
        monkeypatch.setattr(
            suite_data,
            "read_los_setting",
            lambda conn, key, day, name=name, **kw: (
                None if key == "policy.native." + name else read_los_setting(conn, key, day, **kw)
            ),
        )
        with pytest.raises(FactError, match="verified dated value"):
            pull(rt, party, app)
        assert counts(rt) == before
    monkeypatch.setattr(suite_data, "read_los_setting", read_los_setting)
    change = rt.params.propose_change(
        "credit_bureau_score_min", "701", "2027-03-04", "proposer", source="Fictional simulation"
    )
    rt.params.approve_change(change, "approver")
    rt.clock.set(at(2027, 3, 4))
    with pytest.raises(FactError, match="score range"):
        pull(rt, party, app)
    assert counts(rt) == before


@pytest.mark.parametrize(
    ("name", "value", "tax_id", "expected_score", "expected_version"),
    [
        ("credit_bureau_score_min", 400, "000-00-0001", 401, "1.0"),
        ("credit_bureau_score_max", 700, "000-00-0720", 619, "1.0"),
        ("credit_bureau_score_version", "2.0", "000-00-0720", 720, "2.0"),
        ("credit_bureau_score_name", "Other Demo Score", "000-00-0720", 720, "1.0"),
    ],
)
def test_fictional_bureau_each_bound_setting_changes_record(
    rt, monkeypatch, name, value, tax_id, expected_score, expected_version
):
    from tests.services.test_credit_bureau import applicant, pull, values

    rt.clock.set(at(2027, 3, 3))
    app, party = applicant(rt, tax_id)
    change = rt.params.propose_change(name, str(value), rt.clock.today(), "proposer", source="Fictional simulation")
    rt.params.approve_change(change, "approver")
    result = pull(rt, party, app)
    score = values(rt, "credit_score", result.credit_score_id)
    assert (score["score"], score["model_version"]) == (expected_score, expected_version)
    if name == "credit_bureau_score_name":
        assert score["model_name"] == value


def test_fictional_bureau_legacy_parameters_remain_available(rt):
    from tests.services.test_credit_bureau import applicant, pull, values

    rt.conn.execute("DELETE FROM rdd_binding")
    app, party = applicant(rt)
    result = pull(rt, party, app)
    score = values(rt, "credit_score", result.credit_score_id)
    assert (score["score"], score["range_low"], score["range_high"], score["model_version"]) == (720, 300, 850, "1.0")


def test_scorecard_uses_same_checked_bureau_model_and_holds_missing(rt, monkeypatch):
    from los.services import scorecard
    from los.suite_data import read_los_setting
    from tests.services import test_scorecard as fixture

    rt.clock.set(at(2027, 3, 3))
    fixture.srt.__wrapped__(rt)
    old = fixture.pull(rt, "P1")
    fixture.pull(rt, "P2")
    assert scorecard.evaluate(rt, fixture.APP).recommendation.result == "decline"

    change = rt.params.propose_change(
        "credit_bureau_score_version", "2.0", rt.clock.today(), "proposer", source="Fictional simulation"
    )
    rt.params.approve_change(change, "approver")
    assert scorecard.evaluate(rt, fixture.APP).recommendation.result == "not_scored"
    new = fixture.pull(rt, "P1")
    fixture.pull(rt, "P2")
    result = scorecard.evaluate(rt, fixture.APP)
    assert result.recommendation.result == "decline"
    assert result.borrowers[0].credit_score_id == new.credit_score_id != old.credit_score_id
    fixture.fact(rt, "credit_score", new.credit_score_id, "model_name", "Unknown", source="third_party")
    assert scorecard.evaluate(rt, fixture.APP).recommendation.result == "not_scored"
    for name in ("credit_bureau_score_name", "credit_bureau_score_version"):
        monkeypatch.setattr(
            suite_data,
            "read_los_setting",
            lambda conn, key, day, name=name, **kw: (
                None if key == "policy.native." + name else read_los_setting(conn, key, day, **kw)
            ),
        )
        result = scorecard.evaluate(rt, fixture.APP)
        assert result.recommendation.result == "not_scored"
        assert all(b.score is None for b in result.borrowers)


@pytest.mark.parametrize(
    "key",
    [
        "lender.d04.affirmative_before_first_act",
        "lender.d04.withdrawal_suppression",
        "lender.d04.paper_route",
        "lender.d04.fresh_person_class_consent",
        "lender.d04.uncertain_order_review",
    ],
)
@pytest.mark.parametrize("mutation", ["missing", "changed"])
def test_d04_direct_send_individual_policy_holds_atomically(rt, monkeypatch, key, mutation):
    from los.errors import ControlError
    from tests.notices import test_send

    app = test_send.app_rt.__wrapped__(rt)
    app.clock.set(test_send.at(2027, 3, 3))
    test_send.evidence_for(app, "P1")
    original = suite_data.read_los_policy_adoption

    def altered(conn, name, day, **kwargs):
        state = original(conn, name, day, **kwargs)
        if name != key:
            return state
        if mutation == "missing":
            return suite_data.PolicyAdoption("review")
        assert state.status == "active" and state.selected
        return replace(state, selected=replace(state.selected, value="unsupported decision"))

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", altered)
    with pytest.raises(ControlError, match="electronic-delivery policy"):
        test_send.send(app, method="electronic")
    assert app.conn.execute("SELECT COUNT(*) FROM communication").fetchone()[0] == 0
    assert len(test_send.send(app, method="us_mail")) == 1
    monkeypatch.setattr(suite_data, "read_los_policy_adoption", original)
    assert len(test_send.send(app, method="electronic")) == 1


@pytest.mark.parametrize(
    ("notice", "key"),
    [
        ("N-13", "lender.d18.residential_score_route"),
        ("N-12", "lender.d18.other_notice_route"),
        ("N-13", "lender.d18.report_score_use_separate"),
    ],
)
@pytest.mark.parametrize("mutation", ["missing", "changed"])
def test_d18_score_send_individual_route_policy_holds(rt, monkeypatch, notice, key, mutation):
    from los.errors import ControlError
    from los.services import disclosures

    class ReachedRecipients(Exception):
        pass

    def reached(*args, **kwargs):
        raise ReachedRecipients

    monkeypatch.setattr(disclosures, "score_notice_context", reached)
    original = suite_data.read_los_policy_adoption

    def altered(conn, name, day, **kwargs):
        state = original(conn, name, day, **kwargs)
        if name != key:
            return state
        if mutation == "missing":
            return suite_data.PolicyAdoption("review")
        assert state.status == "active" and state.selected
        return replace(state, selected=replace(state.selected, value="unsupported decision"))

    kwargs = dict(
        by="u1",
        method="us_mail",
        credit_request_id=None,
        recipient_party_id=None,
        joint_recipient_party_id=None,
        sent_at=at(2027, 3, 3),
    )
    monkeypatch.setattr(suite_data, "read_los_policy_adoption", altered)
    with pytest.raises(ControlError, match="score-notice policy"):
        disclosures._send_score_notice(rt, "APP1", notice, **kwargs)
    assert rt.conn.execute("SELECT COUNT(*) FROM communication").fetchone()[0] == 0
    monkeypatch.setattr(suite_data, "read_los_policy_adoption", original)
    with pytest.raises(ReachedRecipients):
        disclosures._send_score_notice(rt, "APP1", notice, **kwargs)


@pytest.mark.parametrize(
    ("native", "key", "count", "units"),
    [
        ("DL-04", "deadline.dl_04.row_4", 3, "business days"),
        ("DL-04 receipt", "deadline.dl_04_receipt.row_5", 4, "business days"),
        ("DL-05", "deadline.dl_05.row_6", 3, "business days"),
        ("DL-06", "deadline.dl_06.row_7", 3, "business days"),
        ("DL-07a", "deadline.dl_07a.row_8", 60, "calendar days"),
        ("DL-07b", "deadline.dl_07b.row_9", 30, "days"),
        ("DL-11", "deadline.dl_11.row_8", 30, "days"),
        ("DL-15", "deadline.dl_15.row_16", 3, "business days"),
        ("DL-16 waiting", "deadline.dl_16_waiting.row_18", 3, "business days"),
        ("DL-20", "deadline.dl_20.row_22", 15, "days"),
        ("DL-21", "deadline.dl_21.row_23", 30, "days"),
    ],
)
def test_trid_each_checked_clock_mutation_and_missing(rt, monkeypatch, native, key, count, units):
    from los.deadlines.engine import checked_trid_clock

    day = date(2027, 3, 3)
    assert checked_trid_clock(rt, native, day, count) == count
    original = suite_data.read_los_setting

    def changed(conn, name, selected_day, **kwargs):
        row = original(conn, name, selected_day, **kwargs)
        return replace(row, value={**row.value, "clock": f"{count + 1} {units}"}) if name == key and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert checked_trid_clock(rt, native, day, count) == count + 1

    def invalid(conn, name, selected_day, **kwargs):
        row = original(conn, name, selected_day, **kwargs)
        return replace(row, value={**row.value, "legal_event": "wrong event"}) if name == key and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", invalid)
    assert checked_trid_clock(rt, native, day, count) is None

    def missing(conn, name, selected_day, **kwargs):
        return None if name == key else original(conn, name, selected_day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    assert checked_trid_clock(rt, native, day, count) is None


def test_d11_actual_notice_receipt_checks_scoped_timing_and_missing_source(rt, monkeypatch):
    from pathlib import Path

    from los.db.loader import load_seed
    from los.deadlines.flood_sibling_evidence import flood_notice_timing_blocked
    from los.rules.engine import run_rules
    from los.services.disclosures import record_flood_notice_receipt, send_flood_notice
    from los.workflow.gates.g05_g07 import consummation_gate

    app = "s06-app-1"
    load_seed(rt.conn, rt.catalog, rt.store, Path.cwd() / "data/seed")
    run_rules(rt, app, by="u-officer")
    rt.clock.advance(days=2)
    send_flood_notice(rt, app, by="u-officer", method="us_mail", credit_request_id="s06-cr-1")
    record_flood_notice_receipt(rt, app, rt.clock.now(), by="u-officer")
    assert flood_notice_timing_blocked(rt, app, date(2027, 3, 12))
    assert not flood_notice_timing_blocked(rt, app, date(2027, 3, 13))
    result = consummation_gate(rt, app, consummation_date=date(2027, 3, 12))
    assert "DL-27_NOT_MET" in {blocker.code for blocker in result.blockers}
    _mutate(monkeypatch, "reference.fzd.native_notice_lead_days", lambda row: None)
    assert flood_notice_timing_blocked(rt, app, date(2027, 3, 13))


def test_d11_receipt_preserves_authenticated_pre_adoption_send(rt, monkeypatch):
    from pathlib import Path

    from los.db.loader import load_seed
    from los.deadlines.flood_sibling_evidence import flood_notice_timing_blocked
    from los.rules.engine import run_rules
    from los.services.disclosures import record_flood_notice_receipt, send_flood_notice

    app = "s06-app-1"
    load_seed(rt.conn, rt.catalog, rt.store, Path.cwd() / "data/seed")
    run_rules(rt, app, by="u-officer")
    send_flood_notice(rt, app, by="u-officer", method="us_mail", credit_request_id="s06-cr-1")
    rt.clock.advance(days=2)
    record_flood_notice_receipt(rt, app, rt.clock.now(), by="u-officer")
    assert not flood_notice_timing_blocked(rt, app, date(2027, 3, 3))
    # A backdated transmission recorded after adoption is not historical proof.
    from los.deadlines import flood_sibling_evidence

    original = flood_sibling_evidence.events_of

    def backdated(*args):
        events = original(*args)
        if len(args) > 2 and args[2] == "notice_sent:N-06":
            return [replace(event, recorded_at=rt.clock.now()) for event in events]
        return events

    monkeypatch.setattr(flood_sibling_evidence, "events_of", backdated)
    assert flood_notice_timing_blocked(rt, app, date(2027, 3, 3))


def test_bureau_screen_range_opt_in_uses_checked_current_bounds(rt, monkeypatch):
    from tests.services.test_credit_bureau import applicant

    rt.clock.set(at(2027, 3, 3))
    _, party = applicant(rt)
    rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("bureau-screen", "Officer", json.dumps(["loan_officer"])),
    )

    def call(query=None):
        return call_operation(rt, "bureau-screen", "credit_reports.list", path={"party_id": party}, query=query)

    plain = call()
    assert plain.ok and plain.data == {"items": []}
    change = rt.params.propose_change(
        "credit_bureau_score_min", "400", rt.clock.today(), "proposer", source="Fictional simulation"
    )
    rt.params.approve_change(change, "approver")
    changed = call({"simulator_range": "true"})
    assert changed.ok and changed.data == {"items": [], "simulator_range": {"low": 400, "high": 850}}
    assert call().data == plain.data
    _mutate(monkeypatch, "policy.native.credit_bureau_score_min", lambda row: None)
    missing = call({"simulator_range": "true"})
    assert missing.ok and missing.data == {"items": [], "simulator_range": None}
    assert call().data == plain.data


def test_incompleteness_notice_uses_send_date_and_keeps_recorded_response(rt, monkeypatch):
    from los.deadlines.notice_clocks import incompleteness_cure_due
    from los.errors import FactError
    from los.services import intake
    from los.services.disclosures import send_incompleteness_notice
    from los.workflow.events import events_of
    from los.workflow.states import transition
    from tests.notices import test_n01_n03

    app = test_n01_n03.app_rt.__wrapped__(rt)
    app.clock.set(at(2027, 3, 3))
    transition(app, test_n01_n03.APP, "received", by="u1")
    intake.mark_incomplete(app, test_n01_n03.APP, ["Tax return"], by="u1")
    original = suite_data.read_los_setting
    observed = []

    def selected(conn, key, day, **kwargs):
        row = original(conn, key, day, **kwargs)
        if key == "policy.native.incomplete_cure_days":
            observed.append(day)
            return replace(row, value=20) if row else None
        return row

    def missing(conn, key, day, **kwargs):
        return None if key == "policy.native.incomplete_cure_days" else original(conn, key, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    with pytest.raises(FactError, match="cure period"):
        send_incompleteness_notice(app, test_n01_n03.APP, by="u1", method="us_mail")
    assert app.conn.execute("SELECT COUNT(*) FROM communication").fetchone()[0] == 0
    monkeypatch.setattr(suite_data, "read_los_setting", selected)
    ids = send_incompleteness_notice(app, test_n01_n03.APP, by="u1", method="us_mail", sent_at=at(2027, 3, 3))
    data = json.loads(
        app.conn.execute("SELECT data_snapshot FROM communication WHERE communication_id=?", (ids[0],)).fetchone()[0]
    )
    assert observed and all(day == date(2027, 3, 3) for day in observed)
    assert data["cure_days"] == 20 and data["respond_by"] == "2027-03-23"
    event = events_of(app, test_n01_n03.APP, "notice_sent:N-02")[-1]
    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    assert incompleteness_cure_due(app, test_n01_n03.APP, None, event).due_at == date(2027, 3, 23)
    historical = replace(event, payload={})
    assert incompleteness_cure_due(app, test_n01_n03.APP, None, historical) is None
    app.conn.execute("DELETE FROM rdd_binding")
    assert incompleteness_cure_due(app, test_n01_n03.APP, None, historical).due_at == date(2027, 4, 2)


def test_valuation_prompt_checks_matched_source_and_local_approval(rt, monkeypatch):
    from los.deadlines.notice_clocks import appraisal_copy_due
    from los.workflow.events import Event

    now = rt.clock.now()

    def event(when, recorded=None):
        return Event(1, "V-APP", "EV-08", when, recorded or now, "tester", {"valuation_id": "V"})

    baseline = appraisal_copy_due(rt, "V-APP", None, event(now))
    assert baseline.due_at == date(2027, 3, 1) and "unpublished" not in baseline.note
    change = rt.params.propose_change(
        "valuation_copy_prompt_days", "2", date(2027, 3, 2), "first", source="local review"
    )
    version = rt.params.approve_change(change, "second")
    later = event(at(2027, 3, 2))
    result = appraisal_copy_due(rt, "V-APP", None, later)
    assert result.due_at == date(2027, 3, 4)
    assert f"locally approved unpublished parameter version {version}" in result.note
    early_recorded = event(at(2027, 3, 2), at(2027, 2, 28))
    assert appraisal_copy_due(rt, "V-APP", None, early_recorded).due_at is None
    rt.conn.execute("UPDATE parameter SET value=? WHERE parameter_version_id=?", ("9", version))
    assert appraisal_copy_due(rt, "V-APP", None, later).due_at is None
    rt.conn.execute("UPDATE parameter SET value=? WHERE parameter_version_id=?", ("2", version))
    original = suite_data.read_los_setting

    def missing(conn, key, day, **kwargs):
        return None if key == "policy.native.valuation_copy_prompt_days" else original(conn, key, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    assert appraisal_copy_due(rt, "V-APP", None, later).due_at is None


def test_differential_rate_projection_controls_notice_and_rights(rt, monkeypatch):
    from los.deadlines import rdd_rights
    from los.deadlines.conditions import condition_state
    from los.errors import ControlError
    from los.notices.content import n05_data
    from los.operations.registry import call_operation
    from los.workflow.events import events_of
    from tests.deadlines.test_rdd_rights import rate_case

    app = rate_case.__wrapped__(rt)()
    day = app.clock.today()
    selected = rdd_rights.read_los_setting(
        app.conn,
        "policy.native.offers_differential_rates",
        day,
        unit="none",
        selector="effective_date",
        value_type="boolean",
    )
    assert selected is not None and selected.row_id == "native-offers-differential-rates"
    assert selected.value is True and rdd_rights.differential_rates(app, day) is True
    assert n05_data(app, "APP1")
    original = rdd_rights.read_los_setting

    def changed(conn, key, as_of, **kwargs):
        row = original(conn, key, as_of, **kwargs)
        if key == "policy.native.offers_differential_rates" and row:
            return replace(row, value=False)
        return row

    monkeypatch.setattr(rdd_rights, "read_los_setting", changed)
    assert rdd_rights.differential_rates(app, day) is None
    assert condition_state(app, "APP1", "DL-25") == "open"
    with pytest.raises(ControlError, match="needs review"):
        n05_data(app, "APP1")
    result = call_operation(
        app,
        "u-officer",
        "notices.send",
        path={"application_id": "APP1", "notice_id": "N-05"},
        body={"recipient_party_id": "P1", "method": "us_mail"},
    )
    assert not result.ok
    assert not events_of(app, "APP1", "notice_sent:N-05")
    monkeypatch.setattr(rdd_rights, "read_los_setting", lambda *args, **kwargs: None)
    assert rdd_rights.differential_rates(app, day) is None
    with pytest.raises(ControlError, match="needs review"):
        n05_data(app, "APP1")


def test_bureau_and_scorecard_preserve_approved_local_simulation(rt):
    from los.errors import FactError
    from los.params import release_evidence
    from los.services import credit_bureau, scorecard
    from tests.services import test_scorecard as fixture
    from tests.services.test_credit_bureau import values

    rt.clock.set(at(2027, 3, 3))
    fixture.srt.__wrapped__(rt)
    min_change = rt.params.propose_change(
        "credit_bureau_score_min", "400", "2027-03-04", "proposer", source="Fictional simulation"
    )
    version_change = rt.params.propose_change(
        "credit_bureau_score_version", "2.0", "2027-03-04", "proposer", source="Fictional simulation"
    )
    rt.clock.set(at(2027, 3, 4))
    assert credit_bureau.simulator_range(rt) == (300, 850)
    assert credit_bureau._parameter(rt, "credit_bureau_score_version") == "1.0"
    min_version = rt.params.approve_change(min_change, "approver")
    rt.params.approve_change(version_change, "approver")
    _, status, evidence = release_evidence(
        rt.conn, [{"name": "credit_bureau_score_min", "as_of": "2027-03-04", "version": str(min_version)}]
    )
    assert status == "divergent" and evidence[0]["comparison"] == "divergent"
    assert credit_bureau.simulator_range(rt) == (400, 850)
    first = fixture.pull(rt, "P1")
    fixture.pull(rt, "P2")
    score = values(rt, "credit_score", first.credit_score_id)
    assert (score["range_low"], score["model_version"]) == (400, "2.0")
    result = scorecard.evaluate(rt, fixture.APP)
    assert result.recommendation.result == "decline"
    assert result.borrowers[0].credit_score_id == first.credit_score_id
    rt.conn.execute("UPDATE parameter_change SET status='proposed' WHERE change_id=?", (min_change,))
    with pytest.raises(FactError, match="verified dated value"):
        credit_bureau.simulator_range(rt)


@pytest.mark.parametrize(
    "variant",
    [
        "valid",
        "same_actor",
        "same_document",
        "changed_basis",
        "late",
        "board",
        "before",
        "missing_no_peer",
        "changed_no_peer",
        "missing_compliance",
        "changed_compliance",
    ],
)
def test_d05_zero_peer_signoff_uses_independent_fact_history_and_documents(grt, variant, monkeypatch):  # noqa: F811
    from datetime import timedelta

    from los.workflow.events import record_event
    from los.workflow.gates.g05_g07 import _territory_review_blocker
    from tests.workflow.test_gates_g05_g07 import APP, REQUEST, _codes, _determine, _fact, _g05

    rt = grt
    if variant != "before":
        rt.clock.advance(days=2)
    for user in ("d05-searcher", "d05-signer"):
        rt.conn.execute(
            "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
            (user, user, '["compliance"]'),
        )
    _fact(rt, "credit_request", REQUEST, "product_id", "term_real_estate")
    outcome = "board_policy_required" if variant == "board" else "concurrence_required"
    _determine(rt, "AR-12", APP, outcome, operations_counties=["19153"], record_on_file=True)
    record_event(rt, APP, "determinations_changed", by="setup")

    def document(user):
        result = call_operation(
            rt, user, "documents.record", body={"document_type": "other", "source": "demo", "application_id": APP}
        )
        assert result.ok, result.data
        return result.data["document_id"]

    def write(user, value, doc, reason=None):
        body = {"values": {"territory_review": json.dumps(value)}, "source": "document", "supporting_document_id": doc}
        if reason:
            body["change_reason"] = reason
        result = call_operation(rt, user, "facts.record", path={"entity": "application", "entity_id": APP}, body=body)
        assert result.ok, result.data

    search_doc = document("d05-searcher")
    search = {
        "application_id": APP,
        "credit_request_id": REQUEST,
        "borrower_party_id": "P1",
        "credit_form": "closed_end",
        "product_id": "term_real_estate",
        "counties": ["19153"],
        "institution_ids": [],
        "institutions_complete": True,
        "reviewed_by": "d05-searcher",
        "reviewed_at": rt.clock.now().isoformat(),
        "concurrences": {},
        "similar_credit_search": {
            "complete": True,
            "basis": "documented demo search",
            "lender_policy_reference": "P-2",
            "lender_policy_date": "2027-02-28",
            "peers": {},
        },
    }
    write("d05-searcher", search, search_doc)
    search_fact = rt.store.get("application", APP, "territory_review")
    rt.clock.set(rt.clock.now() + timedelta(seconds=1))
    signer = "d05-searcher" if variant == "same_actor" else "d05-signer"
    sign_doc = search_doc if variant == "same_document" else document(signer)
    sign_at = rt.clock.now() + (timedelta(days=1) if variant == "late" else timedelta())
    signoff = {"search_fact_id": search_fact.fact_id, "reviewed_by": signer, "reviewed_at": sign_at.isoformat()}
    signed_search = dict(search)
    if variant == "changed_basis":
        signed_search["similar_credit_search"] = {**search["similar_credit_search"], "basis": "different search"}
    write(signer, {**signed_search, "zero_peer_signoff": signoff}, sign_doc, "Independent review")
    rt.clock.set(rt.clock.now() + timedelta(seconds=1))
    original_policy = suite_data.read_los_policy_adoption

    def policy(conn, key, day, **kwargs):
        row = original_policy(conn, key, day, **kwargs)
        target = {
            "missing_no_peer": "lender.d05.no_peer_signoff",
            "changed_no_peer": "lender.d05.no_peer_signoff",
            "missing_compliance": "lender.d05.compliance_search_review",
            "changed_compliance": "lender.d05.compliance_search_review",
        }.get(variant)
        if key == target and variant.startswith("missing"):
            return suite_data.PolicyAdoption("review")
        if key == target and row.selected:
            return replace(row, selected=replace(row.selected, value="changed"))
        return row

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", policy)
    blocker = _territory_review_blocker(rt, APP, rt.clock.today())
    if variant != "valid":
        assert blocker is not None
        assert blocker.code == (
            "G05_TERRITORY_REVIEW" if variant == "board" else "G05_TERRITORY_NO_PEER_SIGNOFF_REVIEW"
        )
        return
    assert blocker is None
    assert "DL-33_NOT_MET" in _codes(_g05(rt))
    changed = {**search, "product_id": "other", "zero_peer_signoff": signoff}
    write("d05-signer", changed, sign_doc, "Altered search")
    rt.clock.set(rt.clock.now() + timedelta(seconds=1))
    assert _territory_review_blocker(rt, APP, rt.clock.today()).code == "G05_TERRITORY_NO_PEER_SIGNOFF_REVIEW"


@pytest.mark.parametrize(
    ("lien", "spread", "column"), [(1, "2.5", "first_lien_above_limit"), (2, "3.5", "subordinate_lien")]
)
def test_matched_hpml_real_source_seniority_mutations(grt, monkeypatch, lien, spread, column):  # noqa: F811
    from los.rules.base import RuleContext, evaluate
    from los.rules.sources import DatabaseSource
    from los.services.valuation import record_hpml_limit
    from tests.workflow.test_gates_g05_g07 import COLLATERAL, LINK, REQUEST, _determine, _fact

    db = grt
    price = f"PT-HPML-{REQUEST}"
    _fact(db, "credit_request", REQUEST, "requested_amount", Decimal("900000"))
    _fact(db, "collateral_link", LINK, "lien_position", lien)
    _fact(db, "collateral", COLLATERAL, "county_fips", "01001")
    _fact(db, "collateral", COLLATERAL, "residential_units", 1)
    apor = db.store.get("pricing_terms", price, "apor").value
    _fact(db, "pricing_terms", price, "apr", apor + Decimal(spread), source="system_derived")
    _fact(db, "pricing_terms", price, "rate_spread", Decimal(spread), source="system_derived")
    if lien == 1:
        record_hpml_limit(db, REQUEST, COLLATERAL, by="setup")
        _determine(db, "AR-03", REQUEST, "covered")
        _determine(db, "AR-02", COLLATERAL, "evaluated", principal_dwelling_reg_z=True)

    def run():
        return evaluate("AR-05", RuleContext(DatabaseSource(db.conn, db.catalog, db.params), db.clock.today()), REQUEST)

    actual = run()
    assert actual.outcome == "hpml", actual
    assert actual.details["threshold"] == spread
    assert actual.details["threshold_receipt"]["row_id"] == "continuity-hpml-spreads-snapshot"
    original = suite_data.read_los_setting

    def altered(conn, key, day, **kwargs):
        row = original(conn, key, day, **kwargs)
        return (
            replace(row, value={**row.value, column: str(Decimal(spread) + Decimal("0.1"))})
            if key == "hpml.rate_spread_thresholds" and row
            else row
        )

    monkeypatch.setattr(suite_data, "read_los_setting", altered)
    assert run().outcome == "not_hpml"
    monkeypatch.setattr(
        suite_data,
        "read_los_setting",
        lambda conn, key, day, **kwargs: (
            None if key == "hpml.rate_spread_thresholds" else original(conn, key, day, **kwargs)
        ),
    )
    assert run().outcome == "indeterminate"


@pytest.mark.parametrize("kind", ["certified", "business"])
def test_cev_matched_threshold_mutation(rt, kind):
    from los.rules.base import evaluate
    from los.suite_data import read_los_policy_adoption, read_los_setting
    from tests.rules import test_ar13

    day = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]

    def context():
        if kind == "certified":
            ctx = test_ar13.context(value="1000000.01")
        else:
            ctx = test_ar13.context(
                value="900000",
                purpose="consumer",
                link_facts={"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent"},
                amounts={"fca_business_loan_evidence": {"category": "farming_individual", "reference": "DOC-1"}},
                sale_real_estate="N",
            )
        ctx.as_of = day
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle
        ctx._source.setting = lambda key, when, **kw: read_los_setting(rt.conn, key, when, **kw)
        ctx._source.policy_adoption = lambda key, when, **kw: read_los_policy_adoption(rt.conn, key, when, **kw)
        return ctx

    ctx = context()
    before = evaluate("AR-13", ctx, "CL1")
    assert before.outcome == ("appraisal_certified" if kind == "certified" else "valuation"), before
    original = ctx._source.setting
    field = "certified_above_usd" if kind == "certified" else "business_loan_max_usd"
    changed = "1200000" if kind == "certified" else "800000"

    def modify(key, when, **kw):
        row = original(key, when, **kw)
        return (
            replace(row, value={**row.value, field: changed}) if key == "cev.fca.appraisal_thresholds" and row else row
        )

    ctx._source.setting = modify
    after = evaluate("AR-13", ctx, "CL1")
    assert after.outcome == "appraisal_licensed_or_certified", after
    ctx._source.setting = lambda key, when, **kw: (
        None if key == "cev.fca.appraisal_thresholds" else original(key, when, **kw)
    )
    assert evaluate("AR-13", ctx, "CL1").outcome == "indeterminate"


def test_tolerance_revision_aggregate_and_clocks_use_dated_sources(historical_loan_estimate_app, monkeypatch):  # noqa: F811
    from los.deadlines import engine
    from los.services import tolerance as tolerance_service

    rt = historical_loan_estimate_app
    tolerance_cases.test_tolerance_two_changes_cross_threshold_on_sufficient_information(rt)
    original = suite_data.read_los_setting

    def changed(conn, key, day, **kw):
        selected = original(conn, key, day, **kw)
        return (
            replace(selected, value=Decimal("20"))
            if selected and key == "trid.revision.aggregate_changed_circumstance"
            else selected
        )

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert tolerance_service.preview(rt, tolerance_cases.APP, tolerance_cases.CR).refund == Decimal("121")
    monkeypatch.setattr(
        suite_data,
        "read_los_setting",
        lambda conn, key, day, **kw: (
            None if key == "trid.revision.aggregate_changed_circumstance" else original(conn, key, day, **kw)
        ),
    )
    assert tolerance_service.preview(rt, tolerance_cases.APP, tolerance_cases.CR) is None
    monkeypatch.setattr(suite_data, "read_los_setting", original)
    clock = engine.checked_trid_clock
    monkeypatch.setattr(
        engine,
        "checked_trid_clock",
        lambda rt, name, day, legacy: 1 if name == "DL-04" else clock(rt, name, day, legacy),
    )
    assert tolerance_service.preview(rt, tolerance_cases.APP, tolerance_cases.CR).refund == Decimal("121")
    monkeypatch.setattr(
        engine,
        "checked_trid_clock",
        lambda rt, name, day, legacy: None if name == "DL-04 receipt" else clock(rt, name, day, legacy),
    )
    assert tolerance_service.preview(rt, tolerance_cases.APP, tolerance_cases.CR) is None


def test_tolerance_revision_construction_uses_dated_source(app_rt, monkeypatch):  # noqa: F811
    from los.services import tolerance as tolerance_service

    rt = app_rt
    tolerance_cases.test_tolerance_construction_uses_original_printed_reservation(rt)
    original = suite_data.read_los_setting

    def changed(conn, key, day, **kw):
        selected = original(conn, key, day, **kw)
        if selected and key == "trid.revision.construction_delay":
            value = dict(selected.value)
            value["revision_before_consummation_days"] = "100"
            return replace(selected, value=value)
        return selected

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert tolerance_service.preview(rt, tolerance_cases.APP, tolerance_cases.CR).refund == Decimal("100")
    monkeypatch.setattr(
        suite_data,
        "read_los_setting",
        lambda conn, key, day, **kw: (
            None if key == "trid.revision.construction_delay" else original(conn, key, day, **kw)
        ),
    )
    assert tolerance_service.preview(rt, tolerance_cases.APP, tolerance_cases.CR) is None


def test_tolerance_credit_revision_checks_information_and_receipt_dates(app_rt, monkeypatch):  # noqa: F811
    from los.deadlines import engine
    from los.services import tolerance as tolerance_service

    rt = app_rt
    tolerance_cases.test_tolerance_rate_lock_credit_revision_uses_both_disclosures(rt)
    original = engine.checked_trid_clock
    seen = []

    def checked(rt, name, day, legacy):
        seen.append((name, day))
        return original(rt, name, day, legacy)

    monkeypatch.setattr(engine, "checked_trid_clock", checked)
    assert tolerance_service.preview(rt, tolerance_cases.APP, tolerance_cases.CR).refund == Decimal("0")
    assert ("DL-04", date(2027, 2, 18)) in seen
    assert ("DL-04 receipt", date(2027, 2, 19)) in seen
    monkeypatch.setattr(engine, "checked_trid_clock", lambda rt, name, day, legacy: None)
    assert tolerance_service.preview(rt, tolerance_cases.APP, tolerance_cases.CR) is None


@pytest.mark.parametrize(
    "mutation", ["policy_missing", "policy_changed", "classification_missing", "classification_false"]
)
def test_d03_reduced_decision_requires_active_checked_policy_before_write(drt, monkeypatch, mutation):  # noqa: F811
    from los.errors import ControlError
    from los.workflow.decision import record_decision
    from los.workflow.states import state_for_decision
    from tests.workflow.test_decision import APP, OFFER_TERMS

    drt.clock.set(at(2027, 3, 3))
    assert state_for_decision("approve_reduced", False, rt=drt) == "counter_offered"
    adoption = suite_data.read_los_policy_adoption
    setting = suite_data.read_los_setting

    def changed_adoption(conn, key, day, **kwargs):
        result = adoption(conn, key, day, **kwargs)
        if key == "lender.d03.separate_amounts":
            if mutation == "policy_missing":
                return replace(result, status="review", selected=None)
            if mutation == "policy_changed":
                return replace(result, selected=replace(result.selected, value="unsupported"))
        return result

    def changed_setting(conn, key, day, **kwargs):
        result = setting(conn, key, day, **kwargs)
        if key == "policy.native.reduced_approval_is_adverse":
            if mutation == "classification_missing":
                return None
            if mutation == "classification_false":
                return replace(result, value=False)
        return result

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", changed_adoption)
    monkeypatch.setattr(suite_data, "read_los_setting", changed_setting)
    tables = ("credit_decision", "event", "fact")
    before = {table: drt.conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in tables}
    with pytest.raises(ControlError, match="reduced-approval policy"):
        record_decision(
            drt,
            APP,
            "approve_reduced",
            by="u-appr1",
            risk_rating=5,
            adverse_reasons=["collateral_value"],
            counteroffer_terms=OFFER_TERMS,
            counteroffer_expires_at=date(2027, 4, 1),
        )
    assert before == {table: drt.conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in tables}
    assert state_for_decision("approve_reduced", True, rt=drt) == "approved"


def test_hvcre_checked_sources_follow_origination_date(rt):
    from los.rules.base import evaluate
    from tests.rules import test_ar19

    day = date(2027, 3, 1)
    ctx = test_ar19.context(as_of=date(2027, 3, 3), credit_request={"expected_closing_date": day})
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    original = suite_data.read_los_setting

    def setting(key, as_of, **kwargs):
        return original(rt.conn, key, as_of, **kwargs)

    ctx._source.setting = setting
    ctx._source.policy_adoption = lambda key, as_of, **kw: suite_data.read_los_policy_adoption(
        rt.conn, key, as_of, **kw
    )
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "hvcre" and Decimal(str(result.details["risk_weight_pct"])) == Decimal("150")
    weight = next(row for row in ctx.setting_reads if row.key == "hvcre.exposure.risk_weight")
    assert weight.as_of == day.isoformat() and weight.bundle_id == bundle


@pytest.mark.parametrize("variant", ["changed", "missing", "missing_event"])
def test_hvcre_booking_uses_checked_actual_date_without_partial_writes(rt, monkeypatch, variant):
    from los.errors import ControlError
    from los.workflow import closing
    from tests.workflow import test_closing

    rt = test_closing.crt.__wrapped__(rt)
    test_closing._determine(rt, "AR-19", test_closing.REQUEST, "hvcre", exclusion="", risk_weight_pct="150")
    loan_id = test_closing._funded(rt)
    original = suite_data.read_los_setting
    selected_days = []

    def setting(conn, key, as_of, **kwargs):
        row = original(conn, key, as_of, **kwargs)
        if key == "hvcre.exposure.risk_weight":
            selected_days.append(as_of)
            if variant == "missing":
                return None
            if variant == "changed":
                return replace(row, value=Decimal("175"))
        return row

    monkeypatch.setattr(suite_data, "read_los_setting", setting)
    if variant == "missing_event":
        events = closing.events_of
        monkeypatch.setattr(
            closing, "events_of", lambda rt, app, kind: [] if kind == "EV-16" else events(rt, app, kind)
        )
    if variant == "changed":
        closing.book(rt, loan_id, test_closing.TERMS, test_closing.CLASSIFICATION, by="u-closer")
        assert rt.store.get("loan", loan_id, "risk_weight").value == Decimal("175")
        assert selected_days == [date(2027, 3, 1)]
    else:
        with pytest.raises(ControlError, match="HVCRE"):
            closing.book(rt, loan_id, test_closing.TERMS, test_closing.CLASSIFICATION, by="u-closer")
        assert rt.conn.execute("SELECT count(*) FROM term_set WHERE stage='booked'").fetchone()[0] == 0
        assert rt.conn.execute("SELECT count(*) FROM origination_snapshot").fetchone()[0] == 0
        assert rt.store.get("loan", loan_id, "risk_weight") is None


@pytest.fixture
def dl31_rt(rt):
    from tests.deadlines.test_notice_clocks import app_rt as notice_rt_fixture

    return notice_rt_fixture.__wrapped__(rt)


@pytest.mark.parametrize("kind", ["changed", "missing", "condition"])
def test_dl31_register_clock_selects_final_action_date_and_holds_missing(dl31_rt, monkeypatch, kind):
    from tests.deadlines.test_notice_clocks import at, record, rows

    original = suite_data.read_los_setting
    observed = []

    def read(conn, key, day, **kwargs):
        row = original(conn, key, day, **kwargs)
        if key == "deadline.dl_31.row_26":
            observed.append(day)
            if kind == "missing":
                return None
            value = dict(row.value)
            value["clock" if kind == "changed" else "condition"] = (
                "45 calendar days" if kind == "changed" else "unsupported"
            )
            return replace(row, value=value)
        return row

    monkeypatch.setattr(suite_data, "read_los_setting", read)
    record(
        dl31_rt,
        "hmda_final_action_recorded",
        at(2027, 2, 10),
        credit_request_id="R1",
        final_action_on="2027-02-10",
    )
    item = rows(dl31_rt, "DL-31")[0]
    assert observed == [date(2027, 2, 10)]
    if kind == "changed":
        assert item.due_at == date(2027, 5, 15)
    else:
        assert item.due_at is None and item.status == "open" and "needs review" in item.note


def test_hvcre_definition_checked_percentages_change_actual_rule(rt):
    from los.rules.base import evaluate
    from tests.rules import test_ar19

    day = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]

    def run(field=None, value=None, **kwargs):
        ctx = test_ar19.context(as_of=day, **kwargs)
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle

        def setting(key, when, **params):
            row = suite_data.read_los_setting(rt.conn, key, when, **params)
            if row and key == "hvcre.definition.conditions" and field:
                return None if value is None else replace(row, value={**row.value, field: value})
            return row

        ctx._source.setting = setting
        ctx._source.policy_adoption = lambda key, as_of, **kw: suite_data.read_los_policy_adoption(
            rt.conn, key, as_of, **kw
        )
        return evaluate("AR-19", ctx, "CR1")

    residential = {**test_ar19.ONE_TO_FOUR_FAMILY}
    initial = run(**residential)
    assert initial.outcome == "not_hvcre" and initial.details["exclusion"] == "one_to_four_family"
    assert run("dwelling_share_percent", "51", **residential).outcome == "hvcre"
    assert run().outcome == "hvcre"
    revised = run("contributed_capital_percent", "10")
    assert revised.outcome == "not_hvcre" and revised.details["exclusion"] == "contributed_capital"
    assert run("contributed_capital_percent", None).outcome == "indeterminate"
    assert run("dwelling_share_percent", None, **residential).outcome == "indeterminate"


def test_hvcre_2025_source_dates_are_informational_and_stay_held(rt, monkeypatch):
    from los.rules.base import evaluate
    from tests.rules import test_ar19

    day = date(2025, 1, 1)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    original = suite_data.read_los_setting

    def run(missing=None):
        ctx = test_ar19.context(as_of=day, credit_request={"expected_closing_date": day})
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle
        ctx._source.setting = lambda key, when, **kwargs: (
            None if key == missing else original(rt.conn, key, when, **kwargs)
        )
        ctx._source.policy_adoption = lambda key, as_of, **kw: suite_data.read_los_policy_adoption(
            rt.conn, key, as_of, **kw
        )
        return evaluate("AR-19", ctx, "CR1")

    result = run()
    assert result.outcome == "indeterminate" and result.details["applicability"] == "review_required"
    assert result.details["rule_effective_date"] == "2025-01-01"
    assert result.details["fca_implementation_date"] == "2026-01-01"
    assert result.details["origination_date_basis"] == "expected_closing_provisional"
    rows = {row["key"]: row["row_id"] for row in result.details["setting_evidence"]}
    assert rows["hvcre.definition.conditions"] == "continuity-hvcre-definition-snapshot"
    assert rows["hvcre.fca.implementation_guidance"] == "hvcre-fca-guidance-2026"
    assert rows["lender.d25.guidance_adoption_date"] == "d25-guidance-adoption-date"
    for key in (
        "hvcre.definition.conditions",
        "hvcre.fca.implementation_guidance",
        "lender.d25.guidance_adoption_date",
    ):
        missing = run(key)
        assert missing.outcome == "indeterminate" and "rule_effective_date" not in missing.details


@pytest.mark.parametrize("mutation", ["missing", "changed"])
def test_d23_restricted_reader_keeps_roles_and_logs_policy_review(rt, monkeypatch, mutation):
    from los import monitoring
    from los.errors import RestrictedError
    from tests.test_monitoring import mrt, requested

    database = mrt.__wrapped__(rt)
    requested(database)
    database.clock.set(at(2027, 3, 3))
    monitoring.record(
        database,
        "APP1",
        "P1",
        {"sex": "female", "collection_context": {"channel": "mail", "present": False}},
        by="officer",
        user_roles=["loan_officer"],
    )
    assert monitoring.read(database, "APP1", "P1", by="comp", user_roles=["compliance"])
    monitoring.authorize_lineage_read(database, "APP1", "P1", by="comp", user_roles=["compliance"])
    original = suite_data.read_los_policy_adoption

    def altered(conn, key, day, **kwargs):
        row = original(conn, key, day, **kwargs)
        if key == "lender.d23.restricted_monitoring":
            if mutation == "missing":
                return suite_data.PolicyAdoption("review")
            return replace(row, selected=replace(row.selected, value="unsupported"))
        return row

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", altered)
    for method in (monitoring.read, monitoring.authorize_lineage_read):
        with pytest.raises(RestrictedError, match="policy needs review"):
            method(database, "APP1", "P1", by="comp", user_roles=["compliance"])
        assert not monitoring.access_log_of(database, "APP1")[-1].allowed
        with pytest.raises(RestrictedError, match="Only the role"):
            method(database, "APP1", "P1", by="under", user_roles=["underwriter"])
        assert not monitoring.access_log_of(database, "APP1")[-1].allowed


@pytest.mark.parametrize(
    "name",
    [
        "active_producer",
        "complete_owners",
        "complex_structure_review",
        "control_votes",
        "entity_income",
        "material_owner",
        "natural_person_limit",
        "no_credit_denial",
        "one_owner_method",
    ],
)
def test_d07_each_selected_policy_mutation_controls_candidate(name):
    from types import SimpleNamespace

    from los.rules.ar14_ybs import _D07_POLICIES, _d07_review

    values = {key: expected for key, (_, _, expected) in _D07_POLICIES.items()}
    values.update(natural_person_limit=5, control_votes=Decimal("50"), material_owner=Decimal("10"))

    class Context:
        def matched_release(self):
            return "bundle"

        def policy_adoption(self, key, **kwargs):
            return SimpleNamespace(status="active", bundle_id="bundle")

        def setting(self, key, **kwargs):
            value = values[key.rsplit(".", 1)[-1]]
            return None if value is None else SimpleNamespace(value=value, bundle_id="bundle")

        def verified_ybs_owner_inventory(self, request):
            return "entity", [(Decimal("0.26"), Decimal("0.10"), True), (Decimal("0.26"), Decimal("0.09"), True)]

        def fact(self, *args):
            return "legal_entity"

    def run():
        return _d07_review(Context(), ["entity"], "request")

    active = run()
    assert active["candidate"] == {"closely_held": True, "material_active_producer": True}
    if name in ("natural_person_limit", "control_votes", "material_owner"):
        changed = {"natural_person_limit": 1, "control_votes": Decimal("53"), "material_owner": Decimal("11")}
        values[name] = changed[name]
        result = run()
        if name in ("natural_person_limit", "control_votes"):
            assert result["candidate"]["closely_held"] is False
        else:
            assert result["candidate"]["material_active_producer"] is False
    else:
        values[name] = "unsupported policy"
        result = run()
        assert result["candidate"] is None
        assert f"setting:lender.d07.{name}:verified_dated_row" in result["missing_facts"]
    values[name] = None
    assert f"setting:lender.d07.{name}:verified_dated_row" in run()["missing_facts"]


@pytest.mark.parametrize(
    "name", ["exclusion_review", "separate_legal_limit", "signed_finance_reconciliation", "unique_portfolio"]
)
def test_d16_each_selected_policy_mutation_holds(name):
    from types import SimpleNamespace

    from los.rules.ar15_lending_limit import _D16_POLICIES, _d16_review

    values = dict(_D16_POLICIES)

    class Context:
        as_of = date(2027, 3, 3)

        def matched_release(self):
            return "bundle"

        def policy_adoption(self, key, **kwargs):
            value = values[key.rsplit(".", 1)[-1]]
            row = None if value is None else SimpleNamespace(value=value, bundle_id="bundle")
            return SimpleNamespace(status="active", bundle_id="bundle", selected=row)

        def setting(self, key, **kwargs):
            return SimpleNamespace(value="2027-02-28", bundle_id="bundle")

    def run():
        return _d16_review(Context(), "app")

    target = f"setting:lender.d16.{name}:verified_dated_row"
    assert target not in run()["missing_facts"]
    for value in ("unsupported policy", None):
        values[name] = value
        assert target in run()["missing_facts"]
    assert "application:app:signed_finance_reconciliation" in run()["missing_facts"]
    assert "application:app:unique_portfolio_evidence" in run()["missing_facts"]


def test_atr_asset_threshold_changed_and_missing_reach_qm(rt, monkeypatch):
    from los.rules import ar22_ability_to_repay as atr
    from los.rules.base import RuleContext
    from los.rules.sources import DatabaseSource

    day = date(2027, 5, 1)
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    original = source.setting
    key = "atr.qm.small_creditor.asset_threshold"
    mode = "active"

    def selected(name, on, **kwargs):
        row = original(name, on, **kwargs)
        if name != key:
            return row
        if mode == "missing":
            return None
        return replace(row, value=Decimal("2000000000")) if mode == "changed" and row else row

    source.setting = selected
    ctx = RuleContext(source, day)
    assert source.binding_status() == "matched"
    reached = []

    def calculation(_):
        reached.append(True)
        return {"status": "incomplete"}

    monkeypatch.setattr(atr, "calculate", calculation)
    qm = {
        "application_date": "2027-05-01",
        "consummation_date": "2027-05-01",
        "term_months": 360,
        "negative_amortization": False,
        "interest_only": False,
        "balloon": False,
        "substantially_equal": True,
        "forward_commitment": False,
        "note_amount": "200000",
        "total_loan_amount": "200000",
        "points_and_fees": "5000",
        "assets_by_year": {"2026": "2800000000"},
        "transferred_counts_by_year": {"2026": 1},
        "five_year_max_rate": "0.09",
    }
    assert atr._qm(ctx, qm, {"loan": {}})[0] == "unresolved"
    assert reached == [True], [(row.key, row.value) for row in ctx.setting_reads]
    reached.clear()
    mode = "changed"
    assert atr._qm(ctx, qm, {"loan": {}})[0] == "non_qm"
    assert not reached
    mode = "missing"
    assert atr._qm(ctx, qm, {"loan": {}})[0] == "unresolved"
    assert not reached


def test_d12_single_building_needs_explicit_allocation_after_adoption(grt, monkeypatch):  # noqa: F811
    from los.workflow.gates.g05_g07 import _flood_coverage_blockers
    from tests.workflow.test_gates_g05_g07 import COLLATERAL, LINK, REQUEST, _determine, _fact, _row
    from tests.workflow.test_s09_flood_coverage import _building, _policy

    building = _building("B1")
    _row(grt, "structure", "B1", collateral_id=COLLATERAL)
    _determine(grt, "AR-16", LINK, "designated_loan", required_coverage="50000.00", buildings=[building])
    _policy(grt, "D12-POLICY", "50000.00")

    def check(day):
        return _flood_coverage_blockers(grt, REQUEST, day, "G-05", building_only=True)

    assert not check(date(2027, 3, 2))
    assert "allocation" in check(date(2027, 3, 3))[0].text
    _fact(grt, "insurance_policy", "D12-POLICY", "building_allocations", {"B1": "50000.00"})
    assert not check(date(2027, 3, 3))
    from los.rules.sources import DatabaseSource

    original = DatabaseSource.policy_adoption

    def unavailable(source, key, *args, **kwargs):
        if key == "lender.d12.building_contents_allocations":
            from los.suite_data import PolicyAdoption

            return PolicyAdoption("review")
        return original(source, key, *args, **kwargs)

    monkeypatch.setattr(DatabaseSource, "policy_adoption", unavailable)
    assert "policy" in check(date(2027, 3, 3))[0].text


def test_d11_native_notice_benchmark_changes_or_missing_hold(rt, monkeypatch):
    from los.deadlines.conditions import flood_notice_lead_days

    day = date(2027, 3, 3)
    assert flood_notice_lead_days(rt, day) == 10
    from los.services.flood_timing_review import _selected

    selection = _selected(rt, day)
    assert selection["benchmark"]["key"] == "reference.fzd.native_notice_lead_days"
    assert selection["native_benchmark"]["key"] == "policy.native.flood_notice_lead_days"
    assert selection["benchmark"]["value"] == selection["native_benchmark"]["value"] == 10
    _mutate(monkeypatch, "policy.native.flood_notice_lead_days", lambda row: replace(row, value=12))
    assert flood_notice_lead_days(rt, day) == 12
    _mutate(monkeypatch, "policy.native.flood_notice_lead_days", lambda row: None)
    assert flood_notice_lead_days(rt, day) is None


def test_d12_mandatory_acceptance_and_disputed_review_hold(grt):  # noqa: F811
    from los.workflow.gates.g05_g07 import _flood_coverage_blockers
    from tests.workflow.test_gates_g05_g07 import COLLATERAL, LINK, REQUEST, _determine, _fact, _row
    from tests.workflow.test_s09_flood_coverage import _building, _policy

    _row(grt, "structure", "B1", collateral_id=COLLATERAL)
    _determine(grt, "AR-16", LINK, "designated_loan", required_coverage="50000.00", buildings=[_building("B1")])
    _policy(grt, "D12-PRIVATE", "50000.00", {"B1": "50000.00"})
    _fact(grt, "credit_request", REQUEST, "flood_contents_collateral", {"pledged": False})
    _fact(grt, "insurance_policy", "D12-PRIVATE", "policy_kind", "private")
    names = (
        "policy_kind",
        "private_policy_basis",
        "building_coverage",
        "building_allocations",
        "effective_date",
        "expiry_date",
        "coverage_type",
        "contents_coverage",
        "flood_contents_building_id",
        "carrier",
        "policy_number",
    )

    def assess(basis):
        _fact(grt, "insurance_policy", "D12-PRIVATE", "private_policy_basis", basis)
        versions = {
            name: fact.fact_id if (fact := grt.store.get("insurance_policy", "D12-PRIVATE", name)) else None
            for name in names
        }
        _fact(
            grt,
            "insurance_policy",
            "D12-PRIVATE",
            "flood_private_acceptance",
            {
                "policy_id": "D12-PRIVATE",
                "basis": basis,
                "reference": "assessment-1",
                "reviewed_by": "staff",
                "accepted": True,
                "fact_versions": versions,
            },
        )
        return _flood_coverage_blockers(grt, REQUEST, date(2027, 3, 3), "G-05")

    assert not assess("mandatory_acceptance_reviewed")
    assert "qualified dispute review" in assess("mutual_aid")[0].text

    # Record the review through the same operation used by an authenticated client.
    from tests.workflow.test_gates_g05_g07 import APP

    grt.clock.set(at(2027, 3, 3))
    grt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("d12-compliance", "D12 reviewer", json.dumps(["compliance"])),
    )
    created = call_operation(
        grt,
        "d12-compliance",
        "documents.record",
        body={"application_id": APP, "document_type": "other", "source": "Fictional policy review"},
    )
    assert created.ok, created.data
    document_id = created.data["document_id"]
    updated = call_operation(
        grt,
        "d12-compliance",
        "facts.record",
        path={"entity": "document", "entity_id": document_id},
        body={"values": {"effective_date": "2027-03-03", "hash": "a" * 64}, "source": "document"},
    )
    assert updated.ok, updated.data
    payload = {
        "credit_request_id": REQUEST,
        "policy_id": "D12-PRIVATE",
        "document_id": document_id,
        "qualification": "Specialist experience reviewing private flood coverage",
        "dispute": "Reviewed the mutual-aid coverage and staff assessment",
        "decision": "accepted",
    }

    def review(decision):
        return call_operation(
            grt,
            "d12-compliance",
            "flood.record_policy_dispute_review",
            path={"application_id": APP},
            body={**payload, "decision": decision},
        )

    def closing_coverage():
        return _flood_coverage_blockers(grt, REQUEST, date(2027, 3, 3), "G-05")

    recorded = review("accepted")
    assert recorded.ok, recorded.data
    assert not closing_coverage()
    declined = review("not_accepted")
    assert declined.ok, declined.data
    assert "qualified dispute review" in closing_coverage()[0].text
    assert review("accepted").ok
    assert not closing_coverage()

    _fact(grt, "insurance_policy", "D12-PRIVATE", "building_coverage", Decimal("51000.00"))
    assert "staff acceptance review" in closing_coverage()[0].text
    assert "qualified dispute review" in assess("mutual_aid")[0].text
    assert review("accepted").ok
    assert not closing_coverage()


@pytest.mark.parametrize(
    "key",
    [
        "lender.d11.outside_servicer_notice",
        "lender.d11.model_content_review",
        "lender.d11.other_notice_comparison",
    ],
)
def test_d11_notice_review_policy_missing_and_changed_hold(rt, monkeypatch, key):
    from los.services import flood_notice_review

    day = date(2027, 3, 3)
    original = flood_notice_review.read_los_policy_adoption
    assert flood_notice_review._policies(rt, day) == "active"

    def mutated(conn, name, *args, **kwargs):
        row = original(conn, name, *args, **kwargs)
        if name == key and row.selected is not None:
            return replace(row, selected=replace(row.selected, value="changed"))
        return row

    monkeypatch.setattr(flood_notice_review, "read_los_policy_adoption", mutated)
    assert flood_notice_review._policies(rt, day) is None
    monkeypatch.setattr(flood_notice_review, "read_los_policy_adoption", lambda *args, **kwargs: None)
    assert flood_notice_review._policies(rt, day) is None


@pytest.mark.parametrize("key", ["lender.d19.event_time_revision", "lender.d19.no_automatic_reset"])
def test_d19_revision_policy_on_information_date_holds_bad_source(historical_loan_estimate_app, monkeypatch, key):  # noqa: F811
    from los.services import tolerance

    rt = historical_loan_estimate_app
    tolerance_cases.test_tolerance_two_changes_cross_threshold_on_sufficient_information(rt)
    expected = tolerance.preview(rt, tolerance_cases.APP, tolerance_cases.CR)
    assert expected is not None
    adoption = suite_data.read_los_policy_adoption
    seen = []
    mode = "active"

    def selected(conn, name, day, **kwargs):
        seen.append((name, day))
        # The original fixture predates adoption. Use the real adopted row to
        # exercise the policy branch while retaining its historical event times.
        result = adoption(conn, name, date(2027, 3, 3), **kwargs)
        if name == key and mode == "changed":
            return replace(result, selected=replace(result.selected, value="unsupported"))
        if name == key and mode == "missing":
            return replace(result, status="review", selected=None)
        return result

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", selected)
    assert tolerance.preview(rt, tolerance_cases.APP, tolerance_cases.CR) == expected
    assert any(name == key and day < date(2027, 3, 3) for name, day in seen)
    mode = "changed"
    assert tolerance.preview(rt, tolerance_cases.APP, tolerance_cases.CR) is None
    mode = "missing"
    assert tolerance.preview(rt, tolerance_cases.APP, tolerance_cases.CR) is None


def test_hpml_county_table_controls_live_rule_and_source_digest(rt):
    from los.rules.base import evaluate
    from los.rules.sources import DatabaseSource
    from tests.rules import test_ar05

    day = date(2027, 3, 1)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    evidence = {**test_ar05.baseline_evidence(), "bundle_id": bundle}
    ctx = test_ar05.context(
        credit_request={"requested_amount": Decimal("900000"), "hpml_limit_evidence": evidence},
        collateral={"county_fips": "01001", "residential_units": 1},
        pricing={"rate_spread": Decimal("2.500")},
    )
    database = DatabaseSource(rt.conn, rt.catalog, rt.params)
    ctx._source.binding_status = database.binding_status
    ctx._source.matched_release = database.matched_release
    original = database.setting
    ctx._source.setting = original
    active = evaluate("AR-05", ctx, "CR1")
    assert active.outcome == "hpml", active
    assert any(row.key == "hpml.fhfa.county_limits" and row.as_of == day.isoformat() for row in ctx.setting_reads)

    def changed(key, when, **kwargs):
        row = original(key, when, **kwargs)
        if key == "hpml.fhfa.county_limits" and row:
            return replace(row, value={**row.value, "sha256": "0" * 64})
        return row

    ctx._source.setting = changed
    result = evaluate("AR-05", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert "setting:hpml.fhfa.county_limits:verified_dated_row" in result.missing_facts
    ctx._source.setting = lambda key, when, **kwargs: (
        None if key == "hpml.fhfa.county_limits" else original(key, when, **kwargs)
    )
    assert evaluate("AR-05", ctx, "CR1").outcome == "indeterminate"


def test_hpml_resale_dated_threshold_changes_normal_rule(rt):
    from los.rules.base import evaluate
    from los.rules.sources import DatabaseSource
    from tests.rules import test_ar05

    ctx = test_ar05.documented_prior_sale(
        test_ar05.context(
            purposes=("purchase_dwelling",),
            collateral=test_ar05.seller_facts(85, "200000", "230000"),
        )
    )
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    ctx._source.binding_status = source.binding_status
    ctx._source.matched_release = source.matched_release
    original = source.setting
    ctx._source.setting = original
    first = evaluate("AR-05", ctx, "CR1")
    assert first.outcome == "hpml" and first.details["second_appraisal_required"] is True

    def changed(key, day, **kwargs):
        row = original(key, day, **kwargs)
        if row and key == "hpml.resale_appraisal_conditions":
            rows = [dict(item) for item in row.value]
            rows[0]["increase_percent"] = "20"
            return replace(row, value=rows)
        return row

    ctx._source.setting = changed
    revised = evaluate("AR-05", ctx, "CR1")
    assert revised.outcome == "hpml" and revised.details["second_appraisal_required"] is False
    ctx._source.setting = lambda key, day, **kwargs: (
        None if key == "hpml.resale_appraisal_conditions" else original(key, day, **kwargs)
    )
    missing = evaluate("AR-05", ctx, "CR1")
    assert missing.outcome == "hpml" and missing.details["second_appraisal_status"] == "pending"
    assert "parameter:hpml.resale_appraisal_conditions:dated_row" in missing.missing_facts


@pytest.mark.parametrize("suffix", ["date_scope_review", "property_ltv_evidence"])
def test_d25_checked_policy_controls_real_hvcre_assessment(rt, suffix):
    from los.rules.base import evaluate
    from tests.rules import test_ar19

    day = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    evidence = {**test_ar19.CREDIT_REQUEST["hvcre_capital_evidence"], "as_of_date": day.isoformat()}
    ctx = test_ar19.context(
        as_of=day,
        credit_request={
            "expected_closing_date": day,
            "borrower_contributed_capital": Decimal("1000000"),
            "hvcre_capital_evidence": evidence,
        },
    )
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, when, **kw: suite_data.read_los_setting(rt.conn, key, when, **kw)
    original = suite_data.read_los_policy_adoption
    mode = "active"

    def policy(key, when, **kw):
        result = original(rt.conn, key, when, **kw)
        if key == "lender.d25." + suffix and mode == "changed":
            return replace(result, selected=replace(result.selected, value="unsupported"))
        if key == "lender.d25." + suffix and mode == "missing":
            return replace(result, status="review", selected=None)
        return result

    ctx._source.policy_adoption = policy
    active = evaluate("AR-19", ctx, "CR1")
    assert active.outcome == "not_hvcre" and active.details["exclusion"] == "contributed_capital", active
    for value in ("changed", "missing"):
        mode = value
        result = evaluate("AR-19", ctx, "CR1")
        assert result.outcome == "indeterminate"
        assert f"setting:lender.d25.{suffix}:verified_dated_policy" in result.missing_facts


@pytest.mark.parametrize("key", ["lender.d10.consummation_principal", "lender.d09.historic_replay"])
def test_hpml_closing_policies_hold_at_actual_closing_date(grt, monkeypatch, key):  # noqa: F811
    from types import SimpleNamespace

    from los.workflow.gates import g05_g07 as gate
    from tests.workflow import test_gates_g05_g07 as fixtures

    day = date(2027, 3, 3)
    real = gate.determinations.current
    actual = SimpleNamespace(outcome="hpml", details={"appraisal_required": False, "second_appraisal_required": False})
    monkeypatch.setattr(
        gate.determinations, "current", lambda conn, rule, ident: actual if rule == "AR-05" else real(conn, rule, ident)
    )
    monkeypatch.setattr(gate, "_hpml_principal_matches", lambda *args: True)
    adoption = suite_data.read_los_policy_adoption
    mode = "active"

    def policy(conn, name, when, **kwargs):
        selected = adoption(conn, name, when, **kwargs)
        if name == key and mode == "changed":
            return replace(selected, selected=replace(selected.selected, value="unsupported"))
        if name == key and mode == "missing":
            return replace(selected, status="review", selected=None)
        return selected

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", policy)
    code = "G05_HPML_PRINCIPAL_REVIEW" if key.startswith("lender.d10") else "G05_HPML_HISTORY_REVIEW"

    def codes():
        return {item.code for item in gate._hpml_appraisal_blockers(grt, fixtures.APP, day, grt.clock.now())}

    assert code not in codes()
    for value in ("changed", "missing"):
        mode = value
        assert code in codes()


@pytest.mark.parametrize("key", ["lender.d10.property_area_units", "lender.d10.verified_sources"])
def test_hpml_county_operation_checks_dated_policy_before_write(grt, monkeypatch, key):  # noqa: F811
    from los.errors import FactError
    from los.services import valuation
    from tests.workflow import test_gates_g05_g07 as fixtures

    grt.clock.set(at(2027, 3, 3))
    fixtures._fact(grt, "collateral", fixtures.COLLATERAL, "county_fips", "15003")
    fixtures._fact(grt, "collateral", fixtures.COLLATERAL, "residential_units", 1)
    pricing = grt.conn.execute(
        "SELECT id FROM pricing_terms WHERE credit_request_id=?", (fixtures.REQUEST,)
    ).fetchone()[0]
    fixtures._fact(grt, "pricing_terms", pricing, "rate_set_date", date(2027, 3, 3))
    monkeypatch.setattr(valuation, "run_rules", lambda *args, **kwargs: None)
    adoption = suite_data.read_los_policy_adoption
    mode = "active"

    def policy(conn, name, day, **kwargs):
        result = adoption(conn, name, day, **kwargs)
        if name == key and mode == "changed":
            return replace(result, selected=replace(result.selected, value="unsupported"))
        if name == key and mode == "missing":
            return replace(result, status="review", selected=None)
        return result

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", policy)
    fact_id = valuation.record_hpml_limit(grt, fixtures.REQUEST, fixtures.COLLATERAL, by="u-comp")
    saved = grt.store.get("credit_request", fixtures.REQUEST, "hpml_limit_evidence")
    assert saved.fact_id == fact_id and saved.value["county_fips"] == "15003"
    assert saved.value["amount"] == "1283100" and saved.value["units"] == 1
    for value in ("changed", "missing"):
        mode = value
        with pytest.raises(FactError, match="selection policy needs review"):
            valuation.record_hpml_limit(grt, fixtures.REQUEST, fixtures.COLLATERAL, by="u-comp")
        assert grt.store.get("credit_request", fixtures.REQUEST, "hpml_limit_evidence").fact_id == fact_id


def test_hpml_apor_pricing_policy_requires_supported_selected_row(rt, monkeypatch):
    from los.errors import FactError
    from los.services import pricing
    from tests.services import test_pricing

    rt.clock.set(at(2027, 3, 3))
    adoption = suite_data.read_los_policy_adoption
    mode = "active"

    def policy(conn, name, day, **kwargs):
        result = adoption(conn, name, day, **kwargs)
        if name == "lender.d10.apor_product_date" and mode == "changed":
            return replace(result, selected=replace(result.selected, value="unsupported"))
        if name == "lender.d10.apor_product_date" and mode == "missing":
            return replace(result, status="review", selected=None)
        return result

    monkeypatch.setattr(suite_data, "read_los_policy_adoption", policy)
    _, request = test_pricing.loan(rt, "personal_family_household")
    terms = {**test_pricing.TERMS, "rate_set_date": date(2027, 3, 3)}
    terms_id = pricing.price(rt, request, terms, by=test_pricing.USER)
    facts = rt.store.current("pricing_terms", terms_id)
    assert facts["apor_term_used"].value == 30
    assert facts["apor_table_date"].value <= terms["rate_set_date"]
    for value in ("changed", "missing"):
        mode = value
        with pytest.raises(FactError, match="comparable APOR policy"):
            pricing.price(rt, request, terms, by=test_pricing.USER)


def test_d25_consummated_2025_exposure_keeps_historical_review_on_later_evaluation(grt):  # noqa: F811
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from los.rules.base import RuleContext, evaluate
    from los.rules.sources import DatabaseSource
    from tests.workflow import test_gates_g05_g07 as fixtures

    instant = datetime(2025, 6, 1, 9, 0, tzinfo=ZoneInfo("America/Denver"))
    fixtures._fact(grt, "loan", fixtures.LOAN, "consummated_at", instant, source="system_derived")
    grt.clock.set(at(2027, 3, 3))

    def run():
        ctx = RuleContext(DatabaseSource(grt.conn, grt.catalog, grt.params), date(2027, 3, 3))
        return evaluate("AR-19", ctx, fixtures.REQUEST)

    earlier = run()
    assert earlier.outcome == "indeterminate"
    assert earlier.details["applicability"] == "review_required"
    assert earlier.details["origination_date_basis"] == "actual_consummation"
    assert earlier.details["fca_implementation_date"] == "2026-01-01"
    fixtures._fact(grt, "credit_request", fixtures.REQUEST, "expected_closing_date", date(2027, 3, 3))
    later = run()
    assert later.outcome == "indeterminate"
    assert later.details["applicability"] == "review_required"
    assert later.details["origination_date_basis"] == "actual_consummation"
    assert later.details["setting_evidence"][0]["as_of"] == "2025-06-01"


@pytest.mark.parametrize(
    ("native", "key"),
    [
        ("DL-09", "deadline.dl_09.row_4"),
        ("DL-16 not closed", "deadline.dl_16_not_closed.row_19"),
        ("DL-22", "deadline.dl_22.row_24"),
        ("DL-23", "deadline.dl_23.row_25"),
    ],
)
def test_native_calendar_deadlines_use_dated_clock(rt, monkeypatch, native, key):
    from los.deadlines.engine import _arithmetic, load_rules
    from los.workflow.events import Event

    rule = next(row for row in load_rules(rt.reference_dir) if row.spec_id == native)
    when = at(2027, 3, 3)
    trigger = Event(1, "APP1", rule.trigger, when, when, "u1")
    assert _arithmetic(rt, rule, trigger).due_at == date(2027, 4, 2)
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        return replace(row, value={**row.value, "clock": "31 days"}) if name == key and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert _arithmetic(rt, rule, trigger).due_at == date(2027, 4, 3)

    def missing(conn, name, day, **kwargs):
        return None if name == key else original(conn, name, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    result = _arithmetic(rt, rule, trigger)
    assert result.due_at is None and "review" in result.note


@pytest.mark.parametrize(
    ("native", "key", "initial", "changed_date"),
    [
        ("DL-20", "deadline.dl_20.row_22", date(2027, 3, 5), date(2027, 3, 4)),
        ("DL-21", "deadline.dl_21.row_23", date(2027, 4, 19), date(2027, 4, 20)),
    ],
)
def test_committee_clocks_use_meeting_date_and_checked_row(rt, monkeypatch, native, key, initial, changed_date):
    from los.deadlines.engine import load_rules
    from los.deadlines.notice_clocks import committee_decision_due, committee_notice_due
    from los.workflow.events import Event

    rule = next(row for row in load_rules(rt.reference_dir) if row.spec_id == native)
    when = at(2027, 3, 3)
    trigger = Event(1, "APP1", rule.trigger, when, when, "u1", {"meeting_date": "2027-03-20"})
    read = committee_notice_due if native == "DL-20" else committee_decision_due
    assert read(rt, "APP1", rule, trigger).due_at == initial
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        count = 16 if native == "DL-20" else 31
        return replace(row, value={**row.value, "clock": f"{count} days"}) if name == key and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert read(rt, "APP1", rule, trigger).due_at == changed_date
    monkeypatch.setattr(suite_data, "read_los_setting", lambda conn, name, day, **kw: None)
    result = read(rt, "APP1", rule, trigger)
    assert result.due_at is None and "review" in result.note


def test_hpml_closing_copy_wait_uses_checked_clock(grt, monkeypatch):  # noqa: F811
    from datetime import UTC, datetime

    from los.workflow.events import events_of, record_event
    from los.workflow.gates.valuation_copy import valuation_copy_assessment
    from tests.workflow import test_hpml_closing_evidence as cases

    cases._row(grt, "party", "P2")
    cases._fact(grt, "party", "P2", "party_kind", "individual")
    cases._row(grt, "application_party", "AP2", application_id=cases.APP, party_id="P2")
    cases._fact(grt, "application_party", "AP2", "role", "co_applicant")
    cases._valuation(grt, "CHECKED-COPY-V", "APPRAISER1")
    version = next(e for e in events_of(grt, cases.APP, "EV-08") if e.payload.get("valuation_id") == "CHECKED-COPY-V")
    record_event(
        grt,
        cases.APP,
        "appraisal_copy_delivered",
        by="setup",
        occurred_at=datetime(2027, 2, 20, tzinfo=UTC),
        payload={
            "valuation_id": "CHECKED-COPY-V",
            "version_event_id": version.event_id,
            "recipient_party_id": "P2",
            "method": "in_person",
        },
    )
    closing = date(2027, 3, 1)
    assert valuation_copy_assessment(grt, cases.APP, closing, hpml=True)[0]
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        if name == "deadline.dl_16_waiting.row_18" and row:
            return replace(row, value={**row.value, "clock": "10 business days"})
        return row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert not valuation_copy_assessment(grt, cases.APP, closing, hpml=True)[0]

    def missing(conn, name, day, **kwargs):
        return None if name == "deadline.dl_16_waiting.row_18" else original(conn, name, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    valid, reason, _ = valuation_copy_assessment(grt, cases.APP, closing, hpml=True)
    assert not valid and "review" in reason


def test_hmda_annual_due_uses_reporting_year_end_and_checked_row(rt, monkeypatch):
    from los.deadlines.notice_clocks import annual_due_for_year

    assert annual_due_for_year(2027, rt=rt) == date(2028, 3, 1)
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        if name == "hmda.annual_reporting" and row:
            assert day == date(2027, 12, 31)
            return replace(row, value={**row.value, "month_day": "03-02"})
        return row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert annual_due_for_year(2027, rt=rt) == date(2028, 3, 2)

    def missing(conn, name, day, **kwargs):
        return None if name == "hmda.annual_reporting" else original(conn, name, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    assert annual_due_for_year(2027, rt=rt) is None


def test_review_request_window_uses_receipt_date_and_checked_row(rt, monkeypatch):
    from los.deadlines.notice_clocks import review_window_end
    from los.errors import ControlError
    from los.workflow.events import Event

    when = at(2027, 3, 1)
    event = Event(1, "APP1", "EV-11", when, when, "u1", {"received_at": "2027-03-03"})
    assert review_window_end(rt, event) == date(2027, 4, 2)
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        if name == "deadline.dl_19.row_21" and row:
            assert day == date(2027, 3, 3)
            return replace(row, value={**row.value, "clock": "31 days"})
        return row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert review_window_end(rt, event) == date(2027, 4, 3)
    monkeypatch.setattr(suite_data, "read_los_setting", lambda *args, **kwargs: None)
    with pytest.raises(ControlError, match="clock needs review"):
        review_window_end(rt, event)


def test_trid_receipt_presumption_is_dated_and_actual_receipt_wins(rt, monkeypatch):
    from los.deadlines.trid import receipt_day
    from los.workflow.events import Event

    when = at(2027, 3, 3)
    event = Event(1, "APP1", "revised_le_received", when, when, "u1", {"receipt_basis": "presumed"})
    assert receipt_day(rt, event, presumed_by_default=True) == date(2027, 3, 6)
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        return replace(row, value=4) if name == "trid.presumed_receipt.after_mailing" and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert receipt_day(rt, event, presumed_by_default=True) == date(2027, 3, 8)
    actual = replace(event, payload={"receipt_basis": "presumed", "received_at": "2027-03-04"})
    assert receipt_day(rt, actual, presumed_by_default=True) == date(2027, 3, 4)
    monkeypatch.setattr(suite_data, "read_los_setting", lambda *args, **kwargs: None)
    assert receipt_day(rt, event, presumed_by_default=True) is None
    assert receipt_day(rt, actual, presumed_by_default=True) == date(2027, 3, 4)


@pytest.mark.parametrize(
    "key",
    [
        "deadline.dl_09a.row_5",
        "deadline.dl_09a.row_6",
        "deadline.dl_16.row_17",
        "deadline.dl_18.row_20",
    ],
)
def test_qualitative_deadline_source_must_match_duty(rt, monkeypatch, key):
    from los.deadlines.engine import checked_qualitative_clock

    day = date(2027, 3, 3)
    assert checked_qualitative_clock(rt, key, day)
    original = suite_data.read_los_setting

    def changed(conn, name, when, **kwargs):
        row = original(conn, name, when, **kwargs)
        return replace(row, value={**row.value, "legal_event": "unsupported event"}) if name == key and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert not checked_qualitative_clock(rt, key, day)
    monkeypatch.setattr(suite_data, "read_los_setting", lambda *args, **kwargs: None)
    assert not checked_qualitative_clock(rt, key, day)


@pytest.mark.parametrize(
    ("native", "key", "units", "initial", "changed_date"),
    [
        ("DL-11", "deadline.dl_11.row_8", "days", date(2027, 4, 2), date(2027, 4, 3)),
        ("DL-15", "deadline.dl_15.row_16", "business days", date(2027, 3, 8), date(2027, 3, 9)),
        ("DL-16 waiting", "deadline.dl_16_waiting.row_18", "business days", date(2027, 3, 8), date(2027, 3, 9)),
    ],
)
def test_notice_deadline_consumers_use_checked_row(rt, monkeypatch, native, key, units, initial, changed_date):
    from los.deadlines import notice_clocks
    from los.deadlines.engine import load_rules
    from los.workflow.events import Event

    rule = next(row for row in load_rules(rt.reference_dir) if row.spec_id == native)
    when = at(2027, 3, 3)
    trigger = Event(2, "APP1", rule.trigger, when, when, "u1")
    if native == "DL-11":
        prior = at(2027, 3, 1)
        notice = Event(1, "APP1", notice_clocks.NOTICE_DELIVERED, prior, prior, "u1")
        monkeypatch.setattr(notice_clocks, "events_of", lambda *args: [notice])
        function = notice_clocks.statement_of_reasons_due
    elif native == "DL-15":
        rt.conn.execute(
            "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, "
            "evaluated_at) VALUES ('AR-05', '1', 'application', 'APP1', 'hpml', '{}', ?)",
            (when.isoformat(),),
        )
        function = notice_clocks.hpml_disclosure_due
    else:
        monkeypatch.setattr(notice_clocks, "copy_receipt_day", lambda *args: date(2027, 3, 3))
        function = notice_clocks.hpml_copy_waiting
    assert function(rt, "APP1", rule, trigger).due_at == initial
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        count = 31 if native == "DL-11" else 4
        return replace(row, value={**row.value, "clock": f"{count} {units}"}) if name == key and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert function(rt, "APP1", rule, trigger).due_at == changed_date
    monkeypatch.setattr(suite_data, "read_los_setting", lambda *args, **kwargs: None)
    result = function(rt, "APP1", rule, trigger)
    assert result.due_at is None and "review" in result.note


@pytest.mark.parametrize(
    ("native", "key", "trigger_type"),
    [
        ("DL-09a", "deadline.dl_09a.row_5", "notice_of_incompleteness_sent"),
        ("DL-09a", "deadline.dl_09a.row_6", "notice_sent:N-02"),
        ("DL-16", "deadline.dl_16.row_17", "EV-08"),
        ("DL-18", "deadline.dl_18.row_20", "EV-10"),
    ],
)
def test_qualitative_duty_consumers_hold_unavailable_source(rt, monkeypatch, native, key, trigger_type):
    from los.deadlines import notice_clocks
    from los.deadlines.engine import load_rules
    from los.workflow.events import Event

    rule = next(row for row in load_rules(rt.reference_dir) if row.spec_id == native and row.trigger == trigger_type)
    when = at(2027, 3, 3)
    event = Event(1, "APP1", trigger_type, when, when, "u1")
    if native == "DL-09a":
        monkeypatch.setattr(notice_clocks, "incomplete_notice_proved", lambda *args: (True, date(2027, 4, 2)))
        function = notice_clocks.incompleteness_cure_due
    elif native == "DL-16":
        function = notice_clocks.hpml_copy_due
    else:
        function = notice_clocks.decision_notice_due
    result = function(rt, "APP1", rule, event)
    assert result is not None and "review" not in result.note
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        return replace(row, value={**row.value, "legal_event": "wrong event"}) if name == key and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    result = function(rt, "APP1", rule, event)
    assert result.due_at is None and "review" in result.note
    monkeypatch.setattr(suite_data, "read_los_setting", lambda *args, **kwargs: None)
    result = function(rt, "APP1", rule, event)
    assert result.due_at is None and "review" in result.note


from tests.notices.test_n01_n03 import app_rt as n01_rt  # noqa: E402, F401
from tests.services.test_review import denied as review_denied  # noqa: E402, F401


def test_n01_review_window_uses_checked_row(n01_rt, monkeypatch):  # noqa: F811
    from los.errors import ControlError
    from los.notices.render import notice_of_action_data
    from tests.notices.test_n01_n03 import APP, DECISION

    assert notice_of_action_data(n01_rt, APP, DECISION)["review_request_days"] == 30
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        return replace(row, value={**row.value, "clock": "31 days"}) if name == "deadline.dl_19.row_21" and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert notice_of_action_data(n01_rt, APP, DECISION)["review_request_days"] == 31

    def missing(conn, name, day, **kwargs):
        return None if name == "deadline.dl_19.row_21" else original(conn, name, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    with pytest.raises(ControlError, match="clock needs review"):
        notice_of_action_data(n01_rt, APP, DECISION)


def test_committee_scheduling_checks_dated_notice_clock(review_denied, monkeypatch):  # noqa: F811
    from los.errors import ControlError
    from los.services.review import schedule_committee
    from tests.services.test_review import APP, USER, to_review

    to_review(review_denied)
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        return replace(row, value={**row.value, "clock": "16 days"}) if name == "deadline.dl_20.row_22" and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    with pytest.raises(ControlError, match="less than 16 days"):
        schedule_committee(review_denied, APP, date(2027, 3, 16), by=USER)

    def missing(conn, name, day, **kwargs):
        return None if name == "deadline.dl_20.row_22" else original(conn, name, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    with pytest.raises(ControlError, match="clock needs review"):
        schedule_committee(review_denied, APP, date(2027, 3, 17), by=USER)
    monkeypatch.setattr(suite_data, "read_los_setting", original)
    assert schedule_committee(review_denied, APP, date(2027, 3, 16), by=USER)


def test_external_hmda_submission_uses_checked_annual_clock(rt, monkeypatch):
    from los.errors import WorkflowError
    from los.reports.hmda_completion import record_submission

    rt.clock.set(at(2029, 3, 5))
    body = {
        "submitted_at": at(2027, 3, 2).isoformat(),
        "issuing_agency": "Fictional regulator",
        "acknowledgment": "DEMO-ACK",
        "certifier": "Demo certifier",
        "supporting_document": "Demo document",
    }
    assert record_submission(rt, "2026", body, by="u1")["status"] == "missed"
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        return (
            replace(row, value={**row.value, "month_day": "03-02"}) if name == "hmda.annual_reporting" and row else row
        )

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    body["submitted_at"] = at(2028, 3, 2).isoformat()
    assert record_submission(rt, "2027", body, by="u1")["status"] == "met"
    monkeypatch.setattr(suite_data, "read_los_setting", lambda *args, **kwargs: None)
    body["submitted_at"] = at(2029, 3, 2).isoformat()
    with pytest.raises(WorkflowError, match="annual reporting clock needs review"):
        record_submission(rt, "2028", body, by="u1")
    assert rt.conn.execute("SELECT 1 FROM hmda_external_submission WHERE reporting_year=2028").fetchone() is None


def test_hmda_daily_job_uses_checked_annual_clock(rt, monkeypatch):
    from los.services.daily import _year_end
    from tests.services.test_d13_setting import _events, _setup

    _setup(rt)
    rt.conn.execute("SAVEPOINT annual_probe")
    assert _year_end(rt, date(2028, 1, 3)) == 0
    assert _events(rt)[0]["due_date"] == "2028-03-01"
    rt.conn.execute("ROLLBACK TO annual_probe")
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        return (
            replace(row, value={**row.value, "month_day": "03-02"}) if name == "hmda.annual_reporting" and row else row
        )

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert _year_end(rt, date(2028, 1, 3)) == 0
    assert _events(rt)[0]["due_date"] == "2028-03-02"
    rt.conn.execute("ROLLBACK TO annual_probe")

    def missing(conn, name, day, **kwargs):
        return None if name == "hmda.annual_reporting" else original(conn, name, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    assert _year_end(rt, date(2028, 1, 3)) == 1
    assert not _events(rt)


def test_hmda_annual_requires_retention_metadata(rt, monkeypatch):
    from los.deadlines.notice_clocks import annual_due_for_year

    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        return (
            replace(row, value={**row.value, "minimum_retention_years": "1"})
            if name == "hmda.annual_reporting" and row
            else row
        )

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    assert annual_due_for_year(2027, rt=rt) is None


def test_trid_receipt_recording_uses_checked_presumption(app_rt, monkeypatch):  # noqa: F811
    import hashlib

    from los.errors import ControlError, FactError
    from los.notices.send import record_receipt
    from tests.workflow.test_t04_tolerance_snapshot import APP

    for identifier in ("mail-base", "mail-changed", "mail-missing"):
        content = "Synthetic disclosure"
        app_rt.conn.execute(
            "INSERT INTO communication (communication_id, application_id, template_id, template_version, "
            "recipient_party_id, is_copy, method, sent_at, content, content_sha256, data_snapshot, "
            "created_at, created_by) "
            "VALUES (?, ?, 'N-08-LE', 'test', 'P1', 0, 'us_mail', ?, ?, ?, '{}', ?, 'u1')",
            (
                identifier,
                APP,
                at(2027, 3, 3).isoformat(),
                content,
                hashlib.sha256(content.encode()).hexdigest(),
                app_rt.clock.now().isoformat(),
            ),
        )
    record_receipt(app_rt, "mail-base", at(2027, 3, 6), "presumed", by="u1")
    original = suite_data.read_los_setting

    def changed(conn, name, day, **kwargs):
        row = original(conn, name, day, **kwargs)
        return replace(row, value=4) if name == "trid.presumed_receipt.after_mailing" and row else row

    monkeypatch.setattr(suite_data, "read_los_setting", changed)
    with pytest.raises(FactError, match="2027-03-08"):
        record_receipt(app_rt, "mail-changed", at(2027, 3, 6), "presumed", by="u1")
    record_receipt(app_rt, "mail-changed", at(2027, 3, 8), "presumed", by="u1")

    def missing(conn, name, day, **kwargs):
        return None if name == "trid.presumed_receipt.after_mailing" else original(conn, name, day, **kwargs)

    monkeypatch.setattr(suite_data, "read_los_setting", missing)
    with pytest.raises(ControlError, match="receipt clock needs review"):
        record_receipt(app_rt, "mail-missing", at(2027, 3, 6), "presumed", by="u1")
    assert (
        app_rt.conn.execute("SELECT received_at FROM communication WHERE communication_id='mail-missing'").fetchone()[0]
        is None
    )


def test_no_consummation_native_projection_discloses_determination_hold(rt):
    from los.deadlines.engine import _arithmetic, load_rules
    from los.workflow.events import Event

    rule = next(row for row in load_rules(rt.reference_dir) if row.spec_id == "DL-16 not closed")
    when = at(2027, 3, 3)
    event = Event(1, "APP1", "will_not_consummate", when, when, "u1", {"final_action": "withdrawn"})
    result = _arithmetic(rt, rule, event)
    assert result.due_at == date(2027, 4, 2)
    assert "creditor determination needs review" in result.note


def test_nonconsummation_projection_from_normal_denial_keeps_review_hold(rt):
    from los.deadlines.engine import deadlines_of
    from los.runtime import discover
    from los.workflow.events import events_of
    from los.workflow.states import transition
    from tests.deadlines.test_notice_clocks import determine

    discover()
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES ('APP1', ?, 'u1')", (rt.clock.now().isoformat(),)
    )
    rt.store.set("application", "APP1", "status", "underwriting", source="system_derived", collected_by="u1")
    determine(rt, "AR-05", "hpml", {"appraisal_required": True})
    transition(rt, "APP1", "denied", by="u1", reason="Synthetic denial")
    event = events_of(rt, "APP1", "will_not_consummate")[0]
    assert event.payload["final_action"] == "denied"
    row = next(d for d in deadlines_of(rt, "APP1") if d.deadline_rule_id == "DL-16 not closed")
    assert row.due_at == date(2027, 3, 31)
    assert "creditor determination needs review" in row.note
