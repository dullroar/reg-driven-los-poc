"""Synthetic recorded D15 inputs and explicit unresolved boundaries."""

from datetime import date
from decimal import Decimal

import pytest

from los.rules.ar11_scope_of_financing import _agricultural_income_share
from los.rules.base import RuleContext
from los.rules.sources import DatabaseSource
from los.services.facts import create_row, record_facts
from los.services.intake import add_credit_request, create_application


@pytest.mark.parametrize(("ag_amount", "expected"), [("50000.00", "equal"), ("50000.01", "above")])
def test_recorded_request_proceeds_and_separate_income_are_not_aggregate_credit(seeded_rt, ag_amount, expected):
    rt = seeded_rt
    app = create_application(rt, by="u-officer", channel="in_person")
    ag = Decimal(ag_amount)
    request = add_credit_request(
        rt,
        app,
        {"requested_amount": "100000.00"},
        [
            {"amount": str(ag), "purpose_class": "agricultural"},
            {"amount": str(Decimal("100000.00") - ag), "purpose_class": "personal_family_household"},
        ],
        by="u-officer",
    )
    rows = rt.conn.execute("SELECT id FROM purpose_allocation WHERE credit_request_id=?", (request,)).fetchall()
    facts = [
        (rt.store.get("purpose_allocation", r[0], "amount"), rt.store.get("purpose_allocation", r[0], "purpose_class"))
        for r in rows
    ]
    assert all(amount and purpose for amount, purpose in facts)
    total = sum((amount.value for amount, _ in facts), Decimal(0))
    farm = sum((amount.value for amount, purpose in facts if purpose.value == "agricultural"), Decimal(0))
    assert total == Decimal("100000.00") and farm == ag
    assert ("above" if farm * 2 > total else "equal") == expected
    assert all(amount.source == "applicant_stated" for amount, _ in facts)

    # This statement is a separate measure; it cannot prove aggregate credit or underwriting posture.
    statement = create_row(rt, "financial_statement", by="u-officer", parents={"party_id": "s01-party-1"})
    record_facts(
        rt,
        "financial_statement",
        statement,
        {"period_end": date(2026, 12, 31)},
        by="u-officer",
        source="applicant_stated",
    )
    for amount, agricultural in [("80000.00", True), ("20000.00", False)]:
        line = create_row(rt, "income_line", by="u-officer", parents={"financial_statement_id": statement})
        record_facts(
            rt,
            "income_line",
            line,
            {"amount": amount, "agricultural": agricultural},
            by="u-officer",
            source="applicant_stated",
        )
    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
    assert _agricultural_income_share(ctx, "s01-party-1") == "0.8000"

    repayment = create_row(rt, "repayment_source", by="u-officer", parents={"credit_request_id": request})
    record_facts(
        rt,
        "repayment_source",
        repayment,
        {"rank": 1, "description": "Synthetic farm operating cash flow"},
        by="u-officer",
        source="applicant_stated",
    )
    fact = rt.store.get("repayment_source", repayment, "description")
    assert fact.source == "applicant_stated"
