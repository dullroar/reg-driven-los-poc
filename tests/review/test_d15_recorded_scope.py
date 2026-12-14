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


def test_worksheet_independent_review_and_correction(seeded_rt):
    from los.errors import FactError
    from los.operations.d15 import current_d15, record_worksheet, review_screen
    from los.operations.documents import record_document
    from los.operations.registry import Call

    rt = seeded_rt
    rt.clock.advance(days=2)
    app = create_application(rt, by="u-officer", channel="in_person")
    request = add_credit_request(
        rt,
        app,
        {"requested_amount": "100000.00"},
        [
            {"amount": "60000.00", "purpose_class": "agricultural"},
            {"amount": "40000.00", "purpose_class": "personal_family_household"},
        ],
        by="u-officer",
    )
    document = record_document(
        Call(
            rt=rt,
            user={"user_id": "u-officer"},
            body={"document_type": "other", "source": "Synthetic worksheet", "application_id": app},
        )
    )["document_id"]
    record_facts(
        rt,
        "document",
        document,
        {"effective_date": rt.clock.today(), "hash": "a" * 64},
        by="u-officer",
        source="staff_observed",
    )
    path = {"application_id": app, "credit_request_id": request}

    def sheet(complete=True, agricultural="60000.00", total="100000.00"):
        return record_worksheet(
            Call(
                rt=rt,
                user={"user_id": "u-uw1"},
                path=path,
                body={
                    "evidence": {
                        "document_id": document,
                        "as_of_date": rt.clock.today().isoformat(),
                        "complete": complete,
                        "agricultural": agricultural,
                        "total": total,
                    }
                },
            )
        )

    def review(actor="u-uw2", judgment="supported"):
        return review_screen(Call(rt=rt, user={"user_id": actor}, path=path, body={"judgment": judgment}))

    with pytest.raises(FactError):
        sheet(True, "100000.01", "100000.00")
    with pytest.raises(FactError):
        sheet(True, "60000.001", "100000.00")
    with pytest.raises(FactError):
        record_worksheet(
            Call(
                rt=rt,
                user={"user_id": "u-officer"},
                path=path,
                body={
                    "evidence": {
                        "document_id": document,
                        "as_of_date": rt.clock.today().isoformat(),
                        "complete": True,
                        "agricultural": "60000.00",
                        "total": "100000.00",
                    }
                },
            )
        )
    sheet(False, None, None)
    with pytest.raises(FactError):
        review("u-uw1")
    assert review()["state"] == "held"
    assert current_d15(rt, app, request)["state"] == "held"
    sheet()
    assert current_d15(rt, app, request)["state"] == "held"
    assert review()["state"] == "screen_met"
    assert current_d15(rt, app, request)["state"] == "screen_met"
    sheet(True, "50000.00", "100000.00")
    assert current_d15(rt, app, request)["state"] == "held"
    assert review()["state"] == "specialist_review"
    sheet(True, "50000.01", "100000.00")
    assert review()["state"] == "screen_met"
    record_facts(
        rt,
        "document",
        document,
        {"hash": "b" * 64},
        by="u-officer",
        source="staff_observed",
        change_reason="Corrected worksheet",
    )
    assert current_d15(rt, app, request)["state"] == "held"
    with pytest.raises(FactError):
        review()
    sheet()
    assert review(judgment="uncertain")["state"] == "specialist_review"
    rows = rt.conn.execute("SELECT id FROM purpose_allocation WHERE credit_request_id=?", (request,)).fetchall()
    allocations = {rt.store.get("purpose_allocation", row[0], "purpose_class").value: row[0] for row in rows}
    for agricultural, other, outcome in (
        ("50000.00", "50000.00", "specialist_review"),
        ("50000.01", "49999.99", "screen_met"),
    ):
        for kind, amount in (("agricultural", agricultural), ("personal_family_household", other)):
            record_facts(
                rt,
                "purpose_allocation",
                allocations[kind],
                {"amount": amount},
                by="u-officer",
                source="staff_observed",
                change_reason="Synthetic request boundary",
            )
        assert current_d15(rt, app, request)["state"] == "held"
        assert review()["state"] == outcome
    allocation = rt.conn.execute(
        "SELECT id FROM purpose_allocation WHERE credit_request_id=? LIMIT 1", (request,)
    ).fetchone()[0]
    record_facts(
        rt,
        "purpose_allocation",
        allocation,
        {"amount": "1.00"},
        by="u-officer",
        source="staff_observed",
        change_reason="Changed allocation",
    )
    assert current_d15(rt, app, request)["state"] == "held"
