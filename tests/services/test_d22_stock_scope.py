"""Stock pricing uses only scoped new purchases and reconciled shared cost."""

from datetime import date
from decimal import Decimal

import pytest

from los.errors import FactError
from los.services import intake, pricing
from tests.services.test_a13_shared_eir import record_shared_group, shared_closing_group_loans  # noqa: F401
from tests.services.test_pricing import TERMS, USER, loan
from tests.test_rdd_retention_committee import synthetic_release


def test_prior_request_purchase_does_not_become_a_new_request_cost(rt):
    app, prior = loan(rt, "agricultural")
    prior_stock = pricing.add_stock_purchase(rt, prior, {"amount": "1000.00"}, by=USER)
    current = intake.add_credit_request(
        rt,
        app,
        {"requested_amount": "100000.00", "term_months": 360, "payment_frequency": "monthly"},
        [{"use_of_proceeds": "operating_inputs", "purpose_class": "agricultural", "amount": "100000.00"}],
        by=USER,
    )
    baseline = pricing.price(rt, current, TERMS, by=USER)
    assessment = pricing.assess_current_eir(rt, current)
    assert assessment.status == "current" and assessment.local_stock == ()
    assert rt.store.get("stock_purchase", prior_stock, "amount").value == Decimal("1000.00")
    prior_rate = rt.store.get("pricing_terms", baseline, "eir").value
    new_stock = pricing.add_stock_purchase(rt, current, {"amount": "1000.00"}, by=USER)
    pricing.derive_pricing(rt, current, by=USER)
    assessment = pricing.assess_current_eir(rt, current)
    assert [item.source_id for item in assessment.local_stock] == [new_stock]
    assert assessment.eir > prior_rate


def test_shared_stock_cent_reconciliation_and_scope(rt, shared_closing_group_loans):  # noqa: F811
    from los.services.closing_groups import group_cost_shares, record_group

    app, borrower, first, second, outside = shared_closing_group_loans
    record_group(
        rt,
        app,
        borrower_party_id=borrower,
        closing_date=date(2027, 6, 1),
        closing_evidence="synthetic plan",
        by=USER,
        members=[
            {"credit_request_id": r, "stock_requirement": "required", "stock_evidence": "synthetic terms"}
            for r in (first, second)
        ],
        costs=[
            {
                "kind": "stock",
                "amount": "1.01",
                "description": "new shared stock",
                "source_reference": "synthetic source",
            }
        ],
    )
    left, right = group_cost_shares(rt, first), group_cost_shares(rt, second)
    assert left.status == right.status == "resolved"
    assert left.shares[0].amount == Decimal("0.25")
    assert right.shares[0].amount == Decimal("0.76")
    assert left.shares[0].amount + right.shares[0].amount == Decimal("1.01")
    assert group_cost_shares(rt, outside).status == "not_grouped"
    assert pricing.assess_current_eir(rt, first).eir is None  # no pricing evidence yet


@pytest.mark.parametrize("value", ["equal_split", ""])
def test_released_allocation_method_guards_recording_and_current_shares(
    rt,
    shared_closing_group_loans,  # noqa: F811
    tmp_path,
    monkeypatch,
    value,
):
    from los.services.closing_groups import group_cost_shares

    app, borrower, first, second, _ = shared_closing_group_loans
    recorded = record_shared_group(rt, app, borrower, first, second)
    assert group_cost_shares(rt, first).status == "resolved"
    synthetic_release(rt, tmp_path, monkeypatch, value=value, key="policy.native.eir_allocation_method")

    held = group_cost_shares(rt, first)
    assert held.status == "review"
    assert held.group_id == recorded and held.shares == ()
    with pytest.raises(FactError, match="allocation policy is unavailable or unsupported"):
        record_shared_group(rt, app, borrower, first, second)


def test_added_stock_after_pricing_does_not_show_old_eir_as_current(rt):
    _, request = loan(rt, "agricultural")
    pricing.price(rt, request, TERMS, by=USER)
    before = pricing.assess_current_eir(rt, request)
    pricing.add_stock_purchase(rt, request, {"amount": "1000.00"}, by=USER)
    after = pricing.assess_current_eir(rt, request)
    assert after.eir is None or after.eir > before.eir


def test_recorded_stock_without_amount_withholds_current_eir(rt):
    _, request = loan(rt, "agricultural")
    terms = pricing.price(rt, request, TERMS, by=USER)
    assert rt.store.get("pricing_terms", terms, "eir") is not None
    pricing.add_stock_purchase(rt, request, {}, by=USER)
    result = pricing.assess_current_eir(rt, request)
    assert result.status == "review" and result.eir is None
    assert pricing.derive_pricing(rt, request, by=USER) == []
