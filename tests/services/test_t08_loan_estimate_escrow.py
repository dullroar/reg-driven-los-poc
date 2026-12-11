"""Disclose sourced initial collections without inventing an aggregate adjustment."""

from datetime import date
from decimal import Decimal

import pytest

from los.calc.escrow import Charge, estimate_escrow
from los.errors import FactError
from los.notices.loan_estimate_escrow import initial_escrow_disclosure


def _estimates():
    first = date(2027, 4, 1)
    return estimate_escrow(
        first,
        [
            Charge("tax", Decimal("1205.88"), date(2027, 8, 1), "tax-record"),
            Charge("insurance", Decimal("353.88"), date(2027, 9, 1), "insurance-record"),
        ],
    )


def _initial_items():
    return [
        {"category": "homeowners_insurance", "monthly_amount": "29.49", "months_at_closing": 1},
        {"category": "property_tax", "monthly_amount": "100.49", "months_at_closing": 1},
    ]


@pytest.mark.spec("N-08")
def test_loan_estimate_escrow_total_uses_rounded_lines_without_aggregate_adjustment():
    estimate = _estimates()
    rows = initial_escrow_disclosure(estimate.charges, estimate.monthly, _initial_items())
    assert rows["monthly_exact"] == Decimal("129.98")
    assert rows["exact_total"] == Decimal("129.98")
    assert rows["display_total"] == Decimal("129")
    assert estimate.initial_deposit != rows["exact_total"]
    assert [
        (line["category"], line["monthly"], line["months"], line["amount"], line["display_amount"])
        for line in rows["lines"]
    ] == [
        ("homeowners_insurance", Decimal("29.49"), 1, Decimal("29.49"), Decimal("29")),
        ("property_tax", Decimal("100.49"), 1, Decimal("100.49"), Decimal("100")),
    ]
    assert "aggregate_adjustment" not in rows


@pytest.mark.spec("N-08")
def test_loan_estimate_escrow_omits_uncollected_initial_line_but_keeps_payment():
    estimate = _estimates()
    items = _initial_items()
    items[0]["months_at_closing"] = 0
    rows = initial_escrow_disclosure(estimate.charges, estimate.monthly, items)
    assert rows["monthly_by_category"] == {"homeowners_insurance": Decimal("29.49"), "property_tax": Decimal("100.49")}
    assert [line["category"] for line in rows["lines"]] == ["property_tax"]
    assert rows["display_total"] == 100


@pytest.mark.spec("N-08")
def test_loan_estimate_escrow_separates_flood_coverage_from_homeowners_insurance():
    estimate = _estimates()
    items = _initial_items()
    items[0]["monthly_amount"] = "20"
    items.append({"category": "flood_insurance", "monthly_amount": "9.49", "months_at_closing": 2})
    rows = initial_escrow_disclosure(estimate.charges, estimate.monthly, items)
    assert rows["monthly_by_category"]["flood_insurance"] == Decimal("9.49")
    assert rows["lines"][2]["amount"] == Decimal("18.98")
    assert rows["display_total"] == 139


@pytest.mark.spec("N-08")
@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("monthly_amount", "28.49", "reconcile"),
        ("monthly_amount", "29.491", "exact monthly cents"),
        ("months_at_closing", True, "whole collection months"),
        ("months_at_closing", None, "whole collection months"),
        ("category", "property_tax", "unique supported category"),
    ],
)
def test_loan_estimate_escrow_refuses_missing_or_inconsistent_line_evidence(field, value, message):
    estimate = _estimates()
    items = _initial_items()
    items[0][field] = value
    with pytest.raises(FactError, match=message):
        initial_escrow_disclosure(estimate.charges, estimate.monthly, items)
