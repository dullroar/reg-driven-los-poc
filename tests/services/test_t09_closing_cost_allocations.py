"""Closing Disclosure payer allocations retain the amounts used by later controls."""

from decimal import Decimal

import pytest

from los.calc.closing_cost_allocations import closing_cost_allocations, closing_cost_references


def allocation(
    fee_id="origination",
    section="f1",
    label="Origination Charges",
    amount="169.00",
    **details,
):
    return {
        "fee_id": fee_id,
        "section": section,
        "label": label,
        "amount": amount,
        "paid": {
            "borrower_at": "123.45",
            "borrower_before": "0",
            "seller_at": "40.00",
            "seller_before": "0",
            "others": "5.55",
        },
        "others_name": "Fictional creditor",
        **details,
    }


@pytest.mark.spec("N-08")
def test_closing_disclosure_allocates_payments_by_party_and_keeps_general_credit_separate():
    report = closing_cost_allocations(
        [
            allocation(),
            allocation(
                "prepaid-interest",
                "g2",
                "Prepaid Interest",
                "-10.01",
                kind="prepaid_interest",
                paid={
                    "borrower_at": "-10.01",
                    "borrower_before": "0",
                    "seller_at": "0",
                    "seller_before": "0",
                    "others": "0",
                },
                others_name="",
            ),
            allocation(
                "appraisal",
                "f2",
                "Appraisal",
                "20.11",
                paid={
                    "borrower_at": "0",
                    "borrower_before": "20.11",
                    "seller_at": "0",
                    "seller_before": "0",
                    "others": "0",
                },
                others_name="",
            ),
        ],
        general_lender_credits="2.05",
    )
    assert [row["fee_id"] for row in report["lines"]] == ["origination", "prepaid-interest", "appraisal"]
    assert report["lines"][0]["amount"] == Decimal("169.00")
    assert report["totals"]["loan_costs"]["borrower_before"] == Decimal("20.11")
    assert report["totals"]["other_costs"]["borrower_at"] == Decimal("-10.01")
    assert report["totals"]["closing_costs"]["seller_at"] == Decimal("40.00")
    assert report["totals"]["closing_costs"]["others"] == Decimal("5.55")
    assert report["borrower_paid_before"] == Decimal("20.11")
    assert report["borrower_closing_costs"] == Decimal("131.50")


@pytest.mark.spec("N-08")
def test_closing_disclosure_rejects_missing_payee_and_unreconciled_allocations():
    with pytest.raises(ValueError, match="paying party"):
        closing_cost_allocations([allocation(others_name="")], general_lender_credits="0")
    with pytest.raises(ValueError, match="does not match its allocations"):
        closing_cost_allocations([allocation(amount="170")], general_lender_credits="0")
    with pytest.raises(ValueError, match="unique"):
        closing_cost_allocations([allocation(), allocation()], general_lender_credits="0")


@pytest.mark.spec("N-08")
def test_closing_disclosure_rejects_negative_charges_outside_documented_prepaid_interest():
    row = allocation(
        amount="-0.10",
        paid={
            "borrower_at": "-0.10",
            "borrower_before": "0",
            "seller_at": "0",
            "seller_before": "0",
            "others": "0",
        },
        others_name="",
    )
    with pytest.raises(ValueError, match="negative"):
        closing_cost_allocations([row], general_lender_credits="0")
    with pytest.raises(ValueError, match="whole cents"):
        closing_cost_allocations([allocation(amount="169.005")], general_lender_credits="0")


@pytest.mark.spec("N-08")
def test_closing_disclosure_attributes_change_to_the_exact_other_costs_section():
    estimate = {
        "alternative_cash_table": False,
        "cash_to_close": {"closing_costs": "19.99"},
        "costs": {section: {"exact_total": "0"} for section in ("f1", "f2", "f3", "g1", "g2", "g3", "g4")},
        "prepaid_interest": {"amount": "19.99"},
    }
    actual = {
        "borrower_closing_costs": Decimal("20.00"),
        "general_lender_credits": Decimal("0.00"),
        "totals": {
            "loan_costs": {"borrower_at": Decimal(0), "borrower_before": Decimal(0)},
            "other_costs": {"borrower_at": Decimal("20.00"), "borrower_before": Decimal(0)},
        },
    }
    assert closing_cost_references(estimate, actual, specific_lender_credits=Decimal(0)) == ("Total Other Costs",)
    estimate["cash_to_close"]["closing_costs"] = "5.00"
    with pytest.raises(ValueError, match="do not match its exact total"):
        closing_cost_references(estimate, actual, specific_lender_credits=Decimal(0))


@pytest.mark.spec("N-08")
def test_closing_disclosure_attributes_a_general_credit_only_change():
    estimate = {
        "alternative_cash_table": True,
        "cash_to_close": {"closing_costs": "-15.00"},
        "costs": {section: {"exact_total": "0"} for section in ("f1", "f2", "f3", "g1", "g2", "g3", "g4")},
        "initial_escrow": {"exact_total": "20.00"},
        "general_lender_credits": "5.00",
    }
    actual = {
        "borrower_closing_costs": Decimal("16.00"),
        "general_lender_credits": Decimal("4.00"),
        "totals": {
            "loan_costs": {"borrower_at": Decimal(0), "borrower_before": Decimal(0)},
            "other_costs": {"borrower_at": Decimal("20.00"), "borrower_before": Decimal(0)},
        },
    }
    assert closing_cost_references(estimate, actual, specific_lender_credits=Decimal(0)) == ("Lender Credits",)
