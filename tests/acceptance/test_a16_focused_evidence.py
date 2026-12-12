"""Focused acceptance evidence for independent regulatory duties."""

from pathlib import Path

import pytest

from los.db.loader import load_seed
from los.deadlines.conditions import condition_state
from los.notices.content import n07_data
from los.notices.render import render
from los.rules.base import evaluate
from los.rules.determinations import current
from los.rules.engine import run_rules
from los.services.disclosures import send_flood_notice
from los.services.facts import record_facts
from los.workflow.events import events_of
from tests.rules.test_ar05 import context as hpml_context
from tests.rules.test_ar08 import context as hmda_context
from tests.rules.test_ar13 import context as valuation_context
from tests.rules.test_ar13 import run as valuation_run
from tests.rules.test_ar16 import run as flood_run
from tests.rules.test_ar16_escrow import escrow_context


@pytest.mark.spec("AT-31", "AR-16", "N-06", "N-07", "DL-29")
def test_at31_actual_senior_lien_exception_delivers_conditional_notice_with_n06(rt):
    load_seed(rt.conn, rt.catalog, rt.store, Path.cwd() / "data" / "seed")
    run_rules(rt, "s06-app-1", by="u-officer")
    record_facts(
        rt,
        "collateral_link",
        "s06-cl-1",
        {"lien_position": 2, "senior_lien_flood_coverage_adequate": "Y"},
        by="u-officer",
        source="document",
        change_reason="Senior policy documented",
    )
    run_rules(rt, "s06-app-1", by="u-officer")
    detail = current(rt.conn, "AR-16", "s06-cl-1").details
    assert detail["escrow_required"] is False
    assert detail["escrow_notice_required"] is True and detail["escrow_notice_conditional"] is True
    text = render("N-07", n07_data(rt, "s06-app-1", "s06-cr-1")).text
    assert "Federal law may require" in text and "If we notify you" in text
    assert "Federal law requires us to escrow" not in text
    send_flood_notice(rt, "s06-app-1", by="u-officer", method="us_mail", credit_request_id="s06-cr-1")
    (n06,) = events_of(rt, "s06-app-1", "notice_sent:N-06")
    (n07,) = events_of(rt, "s06-app-1", "notice_sent:N-07")
    assert n06.payload["credit_request_id"] == n07.payload["credit_request_id"] == "s06-cr-1"
    assert n06.payload["flood_notice_pair_id"] == n07.payload["flood_notice_pair_id"]
    assert n06.occurred_at == n07.occurred_at
    assert condition_state(rt, "s06-app-1", "DL-29") == "met"


@pytest.mark.spec("AT-40", "AR-08")
def test_at40_hvcre_agricultural_land_is_not_hmda_primary_agricultural_use():
    ctx = hmda_context(property_uses=("Unknown",))
    ctx._source._facts[("collateral", "C1")]["agricultural_land"] = "Y"
    result = evaluate("AR-08", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert "collateral:C1:hmda_primary_agricultural_use" in result.missing_facts
    assert ("collateral", "C1") in ctx._source._facts
    assert ctx._source._facts[("collateral", "C1")]["agricultural_land"] == "Y"


@pytest.mark.spec("AT-24", "AR-05", "AR-07")
def test_at24_hpml_exemption_and_reg_b_are_independent_on_same_request():
    from decimal import Decimal

    from los.rules.base import Result

    ctx = hpml_context(
        ar22=Result("qualified_mortgage", details={"qm_status": "qualified"}), purposes=("refinance_debt",)
    )
    ctx._source._facts[("purpose_allocation", "PA1")]["amount"] = Decimal("250000")
    ctx._source._facts[("purpose_allocation", "PA1")]["property_improved_or_acquired"] = "C1"
    ctx._source._facts[("collateral", "C1")]["occupancy"] = "principal_residence"
    hpml = evaluate("AR-05", ctx, "CR1")
    assert hpml.outcome == "hpml" and hpml.details["appraisal_required"] is False
    assert hpml.details["second_appraisal_status"] == "not_required"
    reg_b = evaluate("AR-07", ctx, "CR1")
    assert reg_b.outcome == "applies" and reg_b.details["appraisal_copies_required"] is True


@pytest.mark.spec("AT-27", "AR-13")
def test_at27_consumer_appraisal_type_remains_decided_while_income_duty_unknown():
    ctx = valuation_context(value="285000.00", collateral_type="dwelling_1_4", purpose="consumer", sources=())
    result = valuation_run(ctx)
    assert result.outcome == "appraisal_licensed_or_certified"
    assert result.details["income_capacity_documentation_required"] is None
    assert "collateral_link:CL1:income_capacity_basis" in result.missing_facts


@pytest.mark.spec("AT-30", "AR-16")
def test_at30_required_coverage_is_250000_for_partial_association_policy():
    from datetime import date
    from decimal import Decimal

    ctx = escrow_context()
    ctx._source._children[("collateral", "C1", "insurance_policy")] = ["GROUP", "BORROWER"]
    ctx._source._facts[("insurance_policy", "GROUP")] = {
        "policy_kind": "nfip",
        "building_coverage": Decimal("150000"),
        "building_allocations": {"S1": "150000"},
        "effective_date": date(2027, 1, 1),
        "expiry_date": date(2028, 1, 1),
        "flood_escrow_association_provider": "Y",
        "flood_escrow_common_expense": "Y",
    }
    ctx._source._facts[("insurance_policy", "BORROWER")] = {
        "building_coverage": Decimal("100000"),
        "building_allocations": {"S1": "100000"},
        "effective_date": date(2027, 1, 1),
        "expiry_date": date(2028, 1, 1),
    }
    result = flood_run(ctx)
    assert Decimal(result.details["required_coverage"]) == Decimal("250000")
    assert result.details["escrow_required"] is True
    entries = {item["policy_id"]: item for item in result.details["escrow_policies"]}
    assert entries["GROUP"]["exception_bases"] == ["association_policy"]
    assert entries["BORROWER"]["escrow_required"] is True
