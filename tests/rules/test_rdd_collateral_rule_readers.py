"""Dated collateral policy readers retain historical and legal boundaries."""

from dataclasses import replace
from datetime import date
from pathlib import Path

from los.rules.base import evaluate
from los.suite_data import PolicyAdoption, read_los_policy_adoption, read_los_setting
from tests.rules import test_ar13

ROOT = Path(__file__).resolve().parents[2]


def test_d08_minimum_information_policy(rt):
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]

    def run(day, change=None, *, hpml=False):
        ctx = test_ar13.context(
            value="250000", ar05=test_ar13.hpml() if hpml else test_ar13.NO_HPML, collateral_type="dwelling_1_4"
        )
        ctx.as_of = day
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle
        ctx._source.setting = lambda key, when, **kwargs: read_los_setting(rt.conn, key, when, root=ROOT, **kwargs)

        def policy(key, when, **kwargs):
            result = read_los_policy_adoption(rt.conn, key, when, root=ROOT, **kwargs)
            return change(result) if change else result

        ctx._source.policy_adoption = policy
        return evaluate("AR-13", ctx, "CL1")

    day = date(2027, 3, 3)
    assert run(day).outcome == "valuation"
    assert run(day, hpml=True).outcome == "appraisal_licensed_or_certified"
    changed = run(day, lambda p: replace(p, selected=replace(p.selected, value="offered")))
    assert changed.outcome == "indeterminate"
    assert "setting:lender.d08.minimum_information_program:verified_dated_row" in changed.missing_facts
    assert run(day, lambda p: PolicyAdoption("review")).outcome == "indeterminate"
    assert run(date(2027, 3, 1)).outcome == "valuation"
    assert test_ar13.run(test_ar13.context(value="250000")).outcome == "valuation"


def test_flood_escrow_applicability_at_transaction_date(rt):
    from decimal import Decimal

    from los.rules.flood_escrow import UNKNOWN, assess_escrow
    from tests.rules import test_ar16

    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    day = date(2026, 10, 7)
    building = {
        "status": "designated_loan",
        "building_id": "S1",
        "link_id": "CL1",
        "collateral_id": "C1",
        "structure_id": "S1",
        "determination_id": "FD1",
        "cap": "250000",
    }

    def run(event_date, change=None):
        ctx = test_ar16.context(as_of=date(2027, 3, 3), credit_request={"flood_escrow_transaction_date": event_date})
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle

        def setting(key, when, **kwargs):
            row = read_los_setting(rt.conn, key, when, root=ROOT, **kwargs)
            return change(row) if key == "fzd.flood_escrow.applicability" and change else row

        ctx._source.setting = setting
        return assess_escrow(ctx, "CR1", "CL1", "C1", [building], [building], Decimal("250000"))

    active = run(day)
    assert "setting:fzd.flood_escrow.applicability:verified_dated_row" not in active.missing
    changed = run(day, lambda row: replace(row, value={**row.value, "activities": "made"}))
    assert changed.required == UNKNOWN
    assert changed.missing == ("setting:fzd.flood_escrow.applicability:verified_dated_row",)
    assert run(day, lambda row: None).missing == changed.missing
    assert run(date(2015, 12, 31)).missing == changed.missing


def test_flood_escrow_applicability_reaches_ar16(rt):
    from tests.rules import test_ar16

    day = date(2027, 3, 1)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx = test_ar16.context(as_of=day, credit_request={"flood_escrow_transaction_date": day})
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, when, **kwargs: read_los_setting(rt.conn, key, when, root=ROOT, **kwargs)
    ctx._source.policy_adoption = lambda key, when, **kwargs: read_los_policy_adoption(
        rt.conn, key, when, root=ROOT, **kwargs
    )
    active = test_ar16.run(ctx)
    assert "setting:fzd.flood_escrow.applicability:verified_dated_row" not in active.missing_facts
    original = ctx._source.setting
    ctx._source.setting = lambda key, when, **kwargs: (
        None if key == "fzd.flood_escrow.applicability" else original(key, when, **kwargs)
    )
    missing = test_ar16.run(ctx)
    assert "setting:fzd.flood_escrow.applicability:verified_dated_row" in missing.missing_facts
    assert missing.details["escrow_required"] == "Unknown"


def test_statutory_flood_readers_hold_changed_and_missing_sources(rt):
    from tests.rules import test_ar16

    day = date(2027, 3, 1)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]

    def run(key=None, change=None):
        ctx = test_ar16.context(as_of=day, credit_request={"flood_escrow_transaction_date": day})
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle

        def setting(name, when, **kwargs):
            row = read_los_setting(rt.conn, name, when, root=ROOT, **kwargs)
            return change(row) if name == key else row

        ctx._source.setting = setting
        ctx._source.policy_adoption = lambda name, when, **kwargs: read_los_policy_adoption(
            rt.conn, name, when, root=ROOT, **kwargs
        )
        return test_ar16.run(ctx)

    assert run().details["required_coverage"] == "250000.00"
    key = "fzd.coverage_minimum"
    for change in (lambda row: None, lambda row: replace(row, value={})):
        assert f"setting:{key}:verified_dated_row" in run(key, change).missing_facts
    key = "policy.native.flood_cap_at_insurable_value"
    for change in (lambda row: None, lambda row: replace(row, value=False)):
        assert any(key in item for item in run(key, change).missing_facts)
    key = "fzd.nfip.regular_program_maxima"
    changed = run(
        key,
        lambda row: replace(
            row,
            value=[
                {**item, "maximum_usd": "200000"} if item.get("property") == "single_family" else item
                for item in row.value
            ],
        ),
    )
    assert changed.details["required_coverage"] == "200000.00"
    assert any(key in item for item in run(key, lambda row: None).missing_facts)


def test_small_loan_term_dated_reader(rt):
    from decimal import Decimal

    import pytest

    from los.rules.ar16_flood import _exemption
    from los.rules.base import MissingFact
    from tests.rules import test_ar16

    day = date(2027, 3, 1)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx = test_ar16.context(
        as_of=day,
        credit_request={"flood_escrow_transaction_date": day, "note_amount": Decimal("5000"), "term_months": 12},
    )
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def setting(key, when, **kwargs):
        return read_los_setting(rt.conn, key, when, root=ROOT, **kwargs)

    ctx._source.setting = setting
    assert _exemption(ctx, "C1", "CR1") == "small_loan"
    ctx._source.setting = lambda key, when, **kwargs: (
        replace(setting(key, when, **kwargs), value=2)
        if key == "fzd.small_loan.original_term"
        else setting(key, when, **kwargs)
    )
    ctx._source._facts[("credit_request", "CR1")]["term_months"] = 24
    assert _exemption(ctx, "C1", "CR1") == "small_loan"
    ctx._source.setting = lambda key, when, **kwargs: (
        None if key == "fzd.small_loan.original_term" else setting(key, when, **kwargs)
    )
    with pytest.raises(MissingFact, match="fzd.small_loan.original_term"):
        _exemption(ctx, "C1", "CR1")


def test_nfip_all_building_and_contents_categories_from_release(rt):
    from decimal import Decimal

    import pytest

    from los.rules.ar16_flood import _request_buildings, contents_scope
    from los.rules.base import MissingFact
    from tests.rules import test_ar16

    day = date(2027, 3, 1)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    for units, residential, maximum, contents in [
        (1, "Y", "250000", "100000"),
        (3, "Y", "250000", "100000"),
        (5, "Y", "500000", "100000"),
        (0, "N", "500000", "500000"),
    ]:
        ctx = test_ar16.context(
            as_of=day,
            collateral={"residential_units": units},
            structures=[
                {
                    "residential_units": units,
                    "residential_use": residential,
                    "detached_from_primary_residence": "N",
                    "insurable_value": Decimal("800000"),
                }
            ],
            credit_request={"flood_escrow_transaction_date": day},
        )
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle

        def setting(key, when, **kwargs):
            return read_los_setting(rt.conn, key, when, root=ROOT, **kwargs)

        ctx._source.setting = setting
        buildings, _ = _request_buildings(ctx, "CR1", "CL1")
        assert Decimal(buildings[0]["cap"]) == Decimal(maximum)
        ctx._source._facts[("credit_request", "CR1")]["flood_contents_collateral"] = {
            "pledged": True,
            "building_id": "S1",
            "reference": "schedule",
            "nfip_limit": contents,
            "insurable_value": "600000",
        }
        assert Decimal(contents_scope(ctx, "CR1", buildings)["cap"]) == Decimal(contents)
        ctx._source._facts[("credit_request", "CR1")]["flood_contents_collateral"]["nfip_limit"] = "1"
        with pytest.raises(MissingFact):
            contents_scope(ctx, "CR1", buildings)
        ctx._source.setting = lambda key, when, **kwargs: (
            None if key == "fzd.nfip.regular_program_maxima" else setting(key, when, **kwargs)
        )
        with pytest.raises(MissingFact, match="fzd.nfip.regular_program_maxima"):
            _request_buildings(ctx, "CR1", "CL1")


def test_statutory_rows_have_effective_dates_and_authenticated_sources(rt):
    keys = [
        ("fzd.coverage_minimum", "none", "event_date", "object"),
        ("fzd.nfip.regular_program_maxima", "none", "event_date", "table"),
        ("fzd.small_loan.original_term", "year", "origination_date", "integer"),
        ("policy.native.flood_cap_at_insurable_value", "none", "effective_date", "boolean"),
    ]
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    for key, unit, selector, kind in keys:
        args = {"root": ROOT, "unit": unit, "selector": selector, "value_type": kind}
        row = read_los_setting(rt.conn, key, date(2027, 3, 1), **args)
        assert row is not None and row.bundle_id == bundle
        assert read_los_setting(rt.conn, key, date(1900, 1, 1), **args) is None


def test_flood_review_projection_is_one_residential_building(rt, monkeypatch):
    from decimal import Decimal
    from types import SimpleNamespace

    from los.deadlines import flood_duties
    from los.review import fzd
    from tests.review import test_fzd_mapping

    selected = fzd._released_nfip_cap(rt, "r", date(2026, 12, 10), 1)
    assert selected is not None and selected[0] == Decimal("250000") and selected[2] is False
    assert fzd._released_nfip_cap(rt, "r", date(2026, 12, 10), 5) is None
    fake, facts, groups = test_fzd_mapping.sample(monkeypatch)

    def fact(value, ident):
        return SimpleNamespace(value=value, fact_id=ident, collected_at="2027-03-02T12:00:00+00:00")

    facts.update(
        {
            ("flood_determination", "f", "community_participates"): fact("Y", 20),
            ("flood_determination", "f", "sfhdf_document_id"): fact("doc", 32),
            ("document", "doc", "document_type"): fact("flood_determination_form", 33),
            ("structure", "s", "residential_use"): fact("Y", 21),
            ("collateral", "c", "residential_units"): fact(1, 22),
            ("structure", "s", "insurable_value"): fact(Decimal("200000"), 23),
        }
    )
    facts[("flood_determination", "f", "community_participates")].collected_at = "2027-03-01T18:00:00+00:00"
    monkeypatch.setattr(flood_duties, "active_duties", lambda *args: [])
    monkeypatch.setattr(fzd, "_released_nfip_cap", lambda *args: selected)
    case, evidence = test_fzd_mapping.mapped(fake)
    assert case["case"]["insurance"]["max_available_coverage"] == Decimal("200000")
    assert any(item["field"] == "/insurance/max_available_coverage" for item in evidence)
    facts[("structure", "s", "residential_use")].value = "N"
    case, _ = test_fzd_mapping.mapped(fake)
    assert "max_available_coverage" not in case.get("case", {}).get("insurance", {})
    groups["structure"].append({"id": "second"})
    assert test_fzd_mapping.mapped(fake) is None


def test_d12_policy_readers_hold_missing_and_changed(rt):
    from tests.rules import test_ar16

    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    keys = (
        "lender.d12.building_contents_allocations",
        "lender.d12.disputed_policy_review",
        "lender.d12.mandatory_acceptance",
    )

    def run(day, target=None, change=None):
        ctx = test_ar16.context(
            as_of=day,
            credit_request={"flood_escrow_transaction_date": day, "flood_contents_collateral": {"pledged": False}},
        )
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle
        ctx._source.setting = lambda key, when, **kwargs: read_los_setting(rt.conn, key, when, root=ROOT, **kwargs)

        def adoption(key, when, **kwargs):
            row = read_los_policy_adoption(rt.conn, key, when, root=ROOT, **kwargs)
            return change(row) if key == target else row

        ctx._source.policy_adoption = adoption
        return test_ar16.run(ctx)

    active = run(date(2027, 3, 3))
    before = run(date(2027, 3, 1))
    for key in keys:
        missing = f"setting:{key}:verified_dated_row"
        assert missing not in active.missing_facts and missing not in before.missing_facts
        assert missing in run(date(2027, 3, 3), key, lambda row: PolicyAdoption("review")).missing_facts
        assert (
            missing
            in run(
                date(2027, 3, 3), key, lambda row: replace(row, selected=replace(row.selected, value="changed"))
            ).missing_facts
        )
