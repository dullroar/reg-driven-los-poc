"""Scoped RESPA and MLA release-reader proofs with synthetic case evidence."""

import json
import shutil
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from los.rules.ar20_respa_coverage import respa_coverage
from los.rules.ar21_mla_coverage import mla_coverage
from los.rules.base import DictSource, Result, RuleContext
from los.rules.mla_personal_scope import snapshot
from los.rules.sources import DatabaseSource
from los.suite_data import _canonical, _sha, read_los_setting
from tests.rules.test_ar20 import LENDER, decide

ROOT = Path(__file__).resolve().parents[2]
DAY = date(2026, 12, 7)


def matched(ctx, rt, root=None):
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if root is None:
        ctx._source.binding_status = source.binding_status
        ctx._source.setting = source.setting
    else:

        def setting(key, day, **kwargs):
            return read_los_setting(rt.conn, key, day, root=root, **kwargs)

        ctx._source.setting = setting
        ctx._source.binding_status = lambda: (
            "matched"
            if setting("mla.active_duty.order_period", DAY, unit="day", selector="event_date", value_type="integer")
            else "review"
        )
    return ctx


def repin(rt, root, *, order_days=30, volume=None, extend=False):
    """Mutate a narrow checked fixture; no legal or release approval is implied."""
    root.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "suite.lock.json", root / "suite.lock.json")
    for name in ("manifest.json", "config/lending.json", "projections/los.json"):
        target = root / "suite_data" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "suite_data" / name, target)
    config_path = root / "suite_data/config/lending.json"
    projection_path = root / "suite_data/projections/los.json"
    config, projection = (json.loads(path.read_bytes()) for path in (config_path, projection_path))
    for obj in (config, projection):
        row = next(x for x in obj["settings"] if x["key"] == "mla.active_duty.order_period")
        row["rows"][0]["value"] = str(order_days)
        if extend:
            later = dict(row["rows"][0])
            later.update(id="synthetic-2027-order", start="2027-03-03", end="2027-03-04")
            row["rows"].append(later)
    if volume is not None:
        row = next(x for x in config["settings"] if x["key"] == "respa.lender.annual_volume")
        row["consumers"].append("los")
        row["rows"][0]["value"] = volume
        projected = next(x for x in projection["settings"] if x["key"] == "respa.lender.annual_volume")
        projected["rows"][0]["value"] = volume
    overlay = json.loads((ROOT / "docs/rdd-continuity-decisions.json").read_bytes())
    for key in ("mla.consumer_credit.installments", "mla.compliance_dates", "mla.covered_borrower.safe_harbor_timing"):
        item = next(x for x in config["settings"] if x["key"] == key)
        decision = next(x for x in overlay if x["key"] == key)
        row = dict(item["rows"][0])
        row.update(id="synthetic-" + key, start="2026-01-01", end="ongoing", value=decision["value"])
        item["rows"] = [row]
        if "los" not in item["consumers"]:
            item["consumers"].append("los")
        projection["settings"].append(dict(item))
    config_path.write_bytes(_canonical(config))
    projection_path.write_bytes(_canonical(projection))
    manifest_path = root / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for entry in manifest["core"]["files"]:
        if entry["path"] in ("config/lending.json", "projections/los.json"):
            raw = (root / "suite_data" / entry["path"]).read_bytes()
            entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    raw = _canonical(manifest)
    manifest_path.write_bytes(raw)
    lock_path = root / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(raw))
    lock_path.write_bytes(_canonical(lock))
    params = rt.conn.execute("SELECT parameters_json FROM rdd_release").fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), params))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))


def respa_context(lender):
    _, ctx = decide(lender={"limbs": [lender]})
    ctx.as_of = DAY
    for key in ("respa_transaction_basis", "respa_property_basis", "respa_lender_basis"):
        ctx._source._facts[("credit_request", "R")][key]["as_of_date"] = DAY.isoformat()
    ctx._source._facts[("credit_request", "R")]["respa_lender_basis"]["event_date"] = DAY.isoformat()
    return ctx


def volume(amount):
    return {
        "kind": "creditor_volume",
        "source": "reviewed schedule",
        "maker_id": "L",
        "funds_this_loan": True,
        "is_creditor": True,
        "state_agency_or_instrumentality": False,
        "annual_residential_real_estate_loans": amount,
        "period_start": "2025-12-07",
        "period_end": "2026-12-06",
        "annual_period_applies_to_this_loan": True,
    }


class StatusSource(DictSource):
    def mla_draft_events(self, app, request, as_of):
        fresh = RuleContext(self, as_of)
        events = [
            {
                "id": 1,
                "kind": "mla_transaction_attested_draft",
                "payload": {
                    "purpose": "personal_loan",
                    "financed_object": "",
                    "secured_object": "",
                    "cash_out": False,
                    "written_installment_count": 24,
                    "written_agreement_document_id": "DOC",
                    "consumer_credit": True,
                    "reg_z_disclosures_apply": True,
                    "credit_request_id": request,
                    "scope_snapshot": snapshot(fresh, request),
                },
            },
            {
                "id": 2,
                "kind": "mla_own_status_attested_draft",
                "payload": {
                    "party_id": "P",
                    "authority": "title_10",
                    "order_start": getattr(self, "start", "2026-11-07T00:00:00-06:00"),
                    "order_end": getattr(self, "end", "2026-12-08T00:00:00-06:00"),
                },
            },
        ]
        if getattr(self, "simulated", False):
            events[1] = {
                "id": 7,
                "kind": "mla_fictional_bureau_indicator",
                "payload": {"party_id": "P", "method": "fictional_bureau", "result": "covered"},
            }
        return events


def status_context(day=DAY):
    facts = {
        ("credit_request", "R"): {"credit_form": "closed_end", "term_months": 24, "payment_frequency": "monthly"},
        ("party", "P"): {"party_kind": "individual"},
        ("application_party", "A1"): {"role": "applicant", "liability": "primary"},
    }
    children = {("application", "A", "application_party"): ["A1"]}
    parents = {("credit_request", "R", "application"): "A", ("application_party", "A1", "party"): "P"}
    return RuleContext(StatusSource(facts, children, parents, {}, {("AR-01", "R"): "consumer"}), day)


@pytest.mark.spec("AR-20", "AR-21")
def test_installed_scope_and_dated_mla_status(rt):
    lender = matched(respa_context(LENDER), rt)
    supported = respa_coverage(lender, "R")
    assert supported.outcome == "covered"
    annual = matched(respa_context(volume("1000000.01")), rt)
    assert respa_coverage(annual, "R").outcome == "covered"
    ctx = matched(status_context(), rt)
    result = mla_coverage(ctx, "R")
    assert (
        result.outcome == "covered"
        and result.details["status"] == "covered"
        and result.details["source_confidence"] == "staff_attestation_not_independently_authenticated"
    )
    assert {row.key for row in ctx.setting_reads} >= {
        "mla.active_duty.order_period",
        "mla.compliance_dates",
        "mla.consumer_credit.installments",
        "mla.covered_borrower.safe_harbor_timing",
    }
    boundary = matched(status_context(), rt)
    boundary._source.start = "2026-11-08T00:00:00-06:00"
    assert mla_coverage(boundary, "R").outcome == "indeterminate"
    next_day = matched(status_context(date(2026, 12, 8)), rt)
    assert mla_coverage(next_day, "R").details["basis"] == "unresolved"
    current = matched(status_context(date(2027, 3, 3)), rt)
    assert mla_coverage(current, "R").details["basis"] == "unresolved"
    assert len([r for r in current.setting_reads if r.key.startswith("lender.d24.")]) == 5
    future = matched(respa_context(volume("2000000.00")), rt)
    future.as_of = date(2027, 3, 3)
    future._source._facts[("credit_request", "R")]["respa_lender_basis"].update(
        as_of_date="2027-03-03", event_date="2027-03-03"
    )
    assert respa_coverage(future, "R").outcome == "covered"
    future_direct = matched(respa_context(LENDER), rt)
    future_direct.as_of = date(2027, 3, 3)
    assert respa_coverage(future_direct, "R").outcome == "covered"


def test_synthetic_checked_repin_changes_order_and_volume(rt, tmp_path):
    first = tmp_path / "first"
    repin(rt, first, order_days=30, volume="1000000")
    ctx = matched(status_context(), rt, first)
    result = mla_coverage(ctx, "R")
    assert result.outcome == "covered" and result.details["status"] == "covered"
    assert respa_coverage(matched(respa_context(volume("1000000.00")), rt, first), "R").outcome == "indeterminate"
    supported = respa_coverage(matched(respa_context(volume("1000000.01")), rt, first), "R")
    assert supported.outcome == "covered"
    missing_event = matched(respa_context(volume("1000000.01")), rt, first)
    del missing_event._source._facts[("credit_request", "R")]["respa_lender_basis"]["event_date"]
    assert respa_coverage(missing_event, "R").outcome == "indeterminate"
    second = tmp_path / "second"
    repin(rt, second, order_days=31, volume="1100000", extend=True)
    changed = mla_coverage(matched(status_context(), rt, second), "R")
    assert changed.outcome == "indeterminate" and changed.details["consumers"][0]["status"] == "unknown"
    assert respa_coverage(matched(respa_context(volume("1000000.01")), rt, second), "R").outcome == "indeterminate"
    supported = respa_coverage(matched(respa_context(volume("1100000.01")), rt, second), "R")
    assert supported.outcome == "covered"
    future = matched(status_context(date(2027, 3, 3)), rt, second)
    future._source.start, future._source.end = "2027-01-31T00:00:00-06:00", "2027-03-04T00:00:00-06:00"
    assert mla_coverage(future, "R").outcome == "indeterminate"
    assert {r.row_id for r in future.setting_reads} >= {"synthetic-2027-order", "d24-own-method-not-relied-on"}
    unsafe = tmp_path / "unsafe"
    repin(rt, unsafe, order_days=29, volume="1100000")
    assert mla_coverage(matched(status_context(), rt, unsafe), "R").details["basis"] == "source_unavailable"


def test_current_native_dwelling_and_simulation_keep_source_hold(rt):
    day = date(2027, 3, 1)
    ctx = RuleContext.for_test(
        as_of=day,
        facts={
            ("collateral_link", "L"): {"lien_position": 1},
            ("collateral", "C"): {"collateral_type": "dwelling_1_4", "has_structure": "Y", "residential_units": 1},
        },
        children={("credit_request", "R", "collateral_link"): ["L"]},
        parents={("collateral_link", "L", "collateral"): "C"},
        outcomes={("AR-01", "R"): "consumer"},
    )
    result = mla_coverage(matched(ctx, rt), "R")
    assert result.outcome == "not_covered" and result.details["basis"] == "dwelling_lien"
    assert result.details["legal_source_status"] == "available"
    simulation = matched(status_context(day), rt)
    simulation._source.simulated = True
    result = mla_coverage(simulation, "R")
    assert result.outcome == "indeterminate" and result.details["status"] == "covered_simulation"
    assert result.details["check_event_id"] == 7 and result.details["legal_source_status"] == "available"
    assert result.details["safe_harbor"] == "not_established"


def test_coverage_gate_preserves_source_and_policy_review(monkeypatch):
    from los.workflow.gates import mla_coverage_draft as bridge
    from los.workflow.gates.mla_mapr_draft import mapr_blockers

    rt = SimpleNamespace(conn=None, catalog=None, params=None, clock=SimpleNamespace(today=lambda: DAY))
    for outcome in ("covered", "not_covered"):
        for marker in ({"legal_source_status": "unavailable"}, {"policy_status": "unavailable"}):
            monkeypatch.setattr(
                bridge, "evaluate", lambda *args, outcome=outcome, marker=marker: Result(outcome, details=marker)
            )
            assert bridge.coverage_evaluation(rt, "A", "R") == ("review", True)
        monkeypatch.setattr(bridge, "evaluate", lambda *args, outcome=outcome: Result(outcome, details={}))
        assert bridge.coverage_evaluation(rt, "A", "R") == (outcome, False)

    rt.conn = SimpleNamespace(execute=lambda *args: [{"id": "R"}])
    monkeypatch.setattr(
        bridge, "evaluate", lambda *args: Result("not_covered", details={"legal_source_status": "unavailable"})
    )
    blockers = mapr_blockers(rt, "A", "G-05")
    assert [blocker.code for blocker in blockers] == ["G05_MLA_COVERAGE_REVIEW"]
    monkeypatch.setattr(bridge, "evaluate", lambda *args: Result("not_covered", details={}))
    assert mapr_blockers(rt, "A", "G-05") == []


def test_historical_gate_uses_exact_inception_and_scoped_changes(rt, monkeypatch):
    from los.services.facts import create_row
    from los.workflow.gates import mla_coverage_draft as bridge

    monkeypatch.setattr(
        bridge, "evaluate", lambda *args: Result("not_covered", details={"legal_source_status": "unavailable"})
    )
    app = create_row(rt, "application", by="staff")
    rt.store.set("application", app, "received_at", rt.clock.now(), source="staff_observed", collected_by="staff")
    original = create_row(rt, "credit_request", by="staff", parents={"application_id": app})
    sibling = create_row(rt, "credit_request", by="staff", parents={"application_id": app})
    for request in (original, sibling):
        rt.store.set("credit_request", request, "term_months", 24, source="staff_observed", collected_by="staff")
    assert bridge.coverage_evaluation(rt, app, original) == ("historical_operational", False)
    rt.clock.set(datetime(2027, 3, 4, 12, tzinfo=ZoneInfo("America/Chicago")))
    assert bridge.coverage_evaluation(rt, app, original) == ("historical_operational", False)
    binding = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    rt.conn.execute("DELETE FROM rdd_binding")
    assert bridge.coverage_evaluation(rt, app, original) == ("review", True)
    rt.conn.execute("INSERT INTO rdd_binding VALUES (1, ?)", (binding,))
    rt.store.set(
        "credit_request",
        sibling,
        "term_months",
        36,
        source="staff_observed",
        collected_by="staff",
        change_reason="Changed terms",
    )
    assert bridge.coverage_evaluation(rt, app, original) == ("historical_operational", False)
    assert bridge.coverage_evaluation(rt, app, sibling) == ("review", True)
    new = create_row(rt, "credit_request", by="staff", parents={"application_id": app})
    assert bridge.coverage_evaluation(rt, app, new) == ("review", True)
    rt.store.set(
        "credit_request",
        original,
        "term_months",
        36,
        source="staff_observed",
        collected_by="staff",
        change_reason="Changed terms",
    )
    assert bridge.coverage_evaluation(rt, app, original) == ("review", True)


def test_overlay_required_for_dated_product_sources(rt, monkeypatch):
    import los.suite_data as suite_data

    day = date(2027, 3, 3)
    key = "respa.lender.annual_volume"
    args = {"unit": "USD", "selector": "event_date", "value_type": "decimal"}
    selected = read_los_setting(rt.conn, key, day, root=ROOT, **args)
    assert selected is not None and selected.row_id == "continuity-respa-lender-volume-snapshot"
    with monkeypatch.context() as patch:
        patch.setattr(suite_data, "select_continuity_overlay", lambda *args: None)
        assert read_los_setting(rt.conn, key, day, root=ROOT, **args) is None
        source = matched(status_context(day), rt)
        assert mla_coverage(source, "R").details["basis"] == "source_unavailable"


def test_construction_and_installment_changed_values(rt):
    from dataclasses import replace

    from tests.rules.test_ar20 import CONSTRUCTION

    _, ctx = decide(tx=CONSTRUCTION)
    matched(ctx, rt)
    original = respa_coverage(ctx, "R")
    assert original.outcome == "covered"
    row = next(x for x in ctx.setting_reads if x.key == "respa.temporary_and_vacant.coverage")
    source_setting = ctx._source.setting

    def changed_setting(key, day, **kwargs):
        selected = source_setting(key, day, **kwargs)
        if selected is not None and key == "respa.temporary_and_vacant.coverage":
            return replace(selected, value={**selected.value, "construction_term_years": "3"})
        return selected

    ctx._source.setting = changed_setting
    assert respa_coverage(ctx, "R").outcome == "exempt"
    assert row.row_id == "continuity-respa-temporary-vacant-snapshot"

    scoped = matched(status_context(), rt)
    assert mla_coverage(scoped, "R").outcome == "covered"
    original_setting = scoped._source.setting

    def changed_installments(key, day, **kwargs):
        selected = original_setting(key, day, **kwargs)
        if selected is not None and key == "mla.consumer_credit.installments":
            return replace(selected, value={**selected.value, "installments": "24"})
        return selected

    scoped._source.setting = changed_installments
    result = mla_coverage(scoped, "R")
    assert result.outcome == "indeterminate"
    assert result.details["basis"] == "unresolved"


def test_mla_typed_timing_and_mapr_are_separate_from_verified_status(rt):
    from decimal import Decimal

    from los.rules.mla_check_timing_draft import qualifying_status, timing

    day = date(2027, 3, 3)
    common = {"unit": "none", "selector": "event_date", "value_type": "object"}
    row = read_los_setting(rt.conn, "mla.covered_borrower.safe_harbor_timing", day, root=ROOT, **common)
    cap = read_los_setting(
        rt.conn, "mla.mapr.maximum", day, root=ROOT, unit="percent", selector="event_date", value_type="decimal"
    )
    assert row.row_id == "continuity-mla-safe-harbor-snapshot"
    assert cap.row_id == "continuity-mla-mapr-snapshot" and cap.value == Decimal("36")
    start = datetime(2027, 3, 3, 12, tzinfo=ZoneInfo("America/Chicago"))
    checked = datetime(2027, 2, 1, 12, tzinfo=ZoneInfo("America/Chicago"))
    evidence = {
        "method": "dmdc",
        "checked_at": checked,
        "response_at": checked,
        "obligation_at": start,
        "initiation_at": start,
        "route": "initiation",
        "source_verified": True,
        "record_preserved": True,
    }
    days = int(row.value["before_initiation_or_application_days"])
    assert timing(evidence, initiation_days=days) == "eligible"
    assert timing(evidence, initiation_days=days - 1) == "not_established"
    assert qualifying_status(
        {
            **evidence,
            "method": "fictional_bureau",
            "request_id": "R",
            "party_id": "P",
            "source_document_id": "DOC",
            "result": "covered",
        },
        "R",
        "P",
    ) == ("unknown", "not_a_safe_harbor_method")


def test_volume_date_missing_does_not_borrow_later_source(rt):
    annual = matched(respa_context(volume("2000000.00")), rt)
    record = annual._source._facts[("credit_request", "R")]["respa_lender_basis"]
    record["event_date"] = "2026-12-06"
    assert respa_coverage(annual, "R").outcome == "indeterminate"
    direct = matched(respa_context(LENDER), rt)
    direct._source._facts[("credit_request", "R")]["respa_lender_basis"]["event_date"] = "2026-12-06"
    assert respa_coverage(direct, "R").outcome == "covered"


def test_mla_compliance_date_uses_loan_or_explicit_provisional_basis(rt):
    ctx = matched(status_context(), rt)
    result = mla_coverage(ctx, "R")
    assert result.outcome == "covered"
    assert result.details["compliance_date_basis"] == "evaluation_provisional"
    ctx._source._children[("credit_request", "R", "loan")] = ["LOAN"]
    ctx._source._facts[("loan", "LOAN")] = {"consummated_at": datetime(2016, 10, 2, tzinfo=ZoneInfo("America/Chicago"))}
    assert mla_coverage(ctx, "R").details["basis"] == "source_unavailable"
    ctx._source._facts[("loan", "LOAN")] = {}
    assert mla_coverage(ctx, "R").details["basis"] == "transaction_date_unavailable"


def test_mla_legacy_loan_without_date_keeps_native_result(rt):
    legacy = status_context()
    legacy._source._children[("credit_request", "R", "loan")] = ["LOAN"]
    legacy._source._facts[("loan", "LOAN")] = {}
    native = mla_coverage(legacy, "R")
    assert native.outcome == "covered"
    assert "compliance_date" not in native.details
    current = matched(status_context(), rt)
    current._source._children[("credit_request", "R", "loan")] = ["LOAN"]
    current._source._facts[("loan", "LOAN")] = {}
    assert mla_coverage(current, "R").details["basis"] == "transaction_date_unavailable"
