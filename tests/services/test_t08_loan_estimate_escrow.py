"""Disclose sourced initial collections without inventing an aggregate adjustment."""

import json
from datetime import date
from decimal import Decimal

import pytest

from los.calc.escrow import Charge, estimate_escrow
from los.errors import FactError
from los.notices.loan_estimate_escrow import initial_escrow_disclosure
from tests.services.test_disclosures import APP, CR, METHOD, USER, app_rt, key, loan_estimate_fixed_app  # noqa: F401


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


@pytest.mark.spec("N-08")
def test_loan_estimate_escrow_saves_exact_items_and_displays_reflected_costs(loan_estimate_fixed_app):  # noqa: F811
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.registry import Call
    from los.services.disclosures import send_loan_estimate

    rt = loan_estimate_fixed_app
    first = rt.store.get("credit_request", CR, "first_payment_date").value
    key(rt, "document", "DOC-ESCROW")
    record_loan_estimate_evidence(
        Call(
            rt,
            {"user_id": USER},
            {"application_id": APP, "credit_request_id": CR},
            body={
                "evidence_document_id": "DOC-ESCROW",
                "escrow_required": True,
                "escrow_analysis": {
                    "first_payment_date": first.isoformat(),
                    "charges": [
                        {
                            "kind": kind,
                            "amount": amount,
                            "disbursement_date": first.isoformat(),
                            "source": "DOC-ESCROW",
                            "deadlines_reviewed": True,
                        }
                        for kind, amount in [("tax", "1203.00"), ("insurance", "353.88")]
                    ],
                    "line_items": [
                        {"category": "homeowners_insurance", "monthly_amount": "29.49", "months_at_closing": 1},
                        {"category": "property_tax", "monthly_amount": "100.25", "months_at_closing": 1},
                    ],
                },
            },
        )
    )
    identifier = send_loan_estimate(rt, APP, by=USER, method=METHOD)[0]
    row = rt.conn.execute(
        "SELECT content, data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    snapshot = json.loads(row["data_snapshot"])
    assert snapshot["initial_escrow"]["exact_total"] == "129.74"
    assert snapshot["initial_escrow"]["display_total"] == "129"
    assert snapshot["cash_to_close"]["cash_to_close"] == "829.74"
    assert snapshot["cash_to_close_display"]["cash_to_close"] == "829"
    assert "Estimated Escrow: 130" in row["content"]
    assert "Estimated Total Monthly Payment: 180" in row["content"]
    assert "Estimated Closing Costs: 129" in row["content"]
    assert "Homeowner's Insurance: 29.49 per month for 1 mo. — 29" in row["content"]
    assert "Property tax: 100.25 per month; in escrow" in row["content"]
    assert "Insurance: 50.00 per month; partly in escrow" in row["content"]
    assert "Aggregate Adjustment" not in row["content"]
    assert "aggregate_adjustment" not in row["data_snapshot"]


@pytest.mark.spec("N-08")
def test_loan_estimate_appraisal_omission_needs_both_applicability_results(loan_estimate_fixed_app):  # noqa: F811
    from los.notices.content import n08_le_data
    from los.notices.render import render
    from los.operations.loan_estimate import EVIDENCE, record_loan_estimate_evidence
    from los.operations.registry import Call
    from los.workflow.events import events_of

    rt = loan_estimate_fixed_app
    (source,) = events_of(rt, APP, EVIDENCE)
    record_loan_estimate_evidence(
        Call(
            rt,
            {"user_id": USER},
            {"application_id": APP, "credit_request_id": CR},
            body={
                "evidence_document_id": source.evidence_document_ids[0],
                "purchase": {**source.payload["purchase"], "appraisal_applies": False},
            },
        )
    )

    def determine(rule, outcome, **details):
        stamp = rt.clock.now().isoformat()
        rt.conn.execute(
            "UPDATE determination SET superseded_at = ? WHERE rule_id = ? AND subject_id = ?", (stamp, rule, CR)
        )
        rt.conn.execute(
            "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details,"
            " evaluated_at) VALUES (?, '1', 'credit_request', ?, ?, ?, ?)",
            (rule, CR, outcome, json.dumps(details), stamp),
        )

    determine("AR-07", "does_not_apply", appraisal_copies_required=False)
    determine("AR-05", "indeterminate")
    with pytest.raises(FactError, match="Appraisal"):
        n08_le_data(rt, APP, CR)
    determine("AR-05", "not_hpml")
    snapshot = n08_le_data(rt, APP, CR)
    assert "appraisal_statements" not in snapshot
    assert "appraisal_statements" in snapshot["not_applicable"]
    assert "may order an appraisal" not in render("N-08-LE", snapshot).text
