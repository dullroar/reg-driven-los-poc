"""Shared closing costs affect each loan’s effective interest rate."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import pytest

from los.services import intake, pricing
from tests.services.test_pricing import USER

TERMS = {"note_rate": "6.500", "rate_type": "fixed", "rate_set_date": date(2027, 3, 1)}


@pytest.fixture
def shared_closing_group_loans(rt):
    app = intake.create_application(rt, by=USER, channel="in_person")
    borrower = intake.add_party(rt, app, {"party_kind": "individual"}, "borrower", "primary", True, by=USER).party_id
    requests = []
    for amount in ("100000.00", "300000.00", "200000.00"):
        requests.append(
            intake.add_credit_request(
                rt,
                app,
                {"requested_amount": amount, "term_months": 12, "payment_frequency": "annual"},
                [{"use_of_proceeds": "operating_inputs", "purpose_class": "agricultural", "amount": amount}],
                by=USER,
            )
        )
    first, second, outside = requests
    for request, amount in ((first, "1000.00"), (outside, "200.00")):
        pricing.add_fee(
            rt,
            request,
            {"fee_type": "origination", "amount": amount, "paid_to_category": "creditor", "paid_by": "applicant"},
            by=USER,
        )
    return app, borrower, first, second, outside


def record_shared_group(rt, app, borrower, first, second):
    from los.services.closing_groups import record_group

    return record_group(
        rt,
        app,
        borrower_party_id=borrower,
        closing_date=date(2027, 6, 1),
        closing_evidence="common-closing-1",
        by=USER,
        members=[
            {"credit_request_id": request, "stock_requirement": "required", "stock_evidence": "stock-required"}
            for request in (first, second)
        ],
        costs=[
            {"kind": "stock", "amount": "1000.00", "description": "Shared stock", "source_reference": "stock-1"},
            {
                "kind": "origination",
                "amount": "500.00",
                "description": "Shared origination",
                "source_reference": "fee-1",
                "paid_by": "applicant",
                "paid_to_category": "creditor",
                "one_time_loan_making_charge": True,
            },
        ],
    )


def test_shared_closing_group_fixture_setup(rt, shared_closing_group_loans):
    app, borrower, first, second, outside = shared_closing_group_loans
    assert len({first, second, outside}) == 3
    assert rt.store.get("credit_request", first, "requested_amount").value == Decimal("100000")
    assert rt.store.get("credit_request", second, "requested_amount").value == Decimal("300000")
    assert rt.store.get("credit_request", outside, "requested_amount").value == Decimal("200000")


def test_shared_closing_group_three_rates_match_one_period_cashflows(rt, shared_closing_group_loans):
    app, borrower, first, second, outside = shared_closing_group_loans
    record_shared_group(rt, app, borrower, first, second)
    term_ids = [pricing.price(rt, request, TERMS, by=USER) for request in (first, second, outside)]
    # One-period DCF: (final net repayment / net proceeds - 1) * 100.
    # Net proceeds = principal - stock - shared/local fees; repayment subtracts returned stock.
    flows = (("98625", "106250"), ("298875", "318750"), ("199800", "213000"))
    expected = [
        ((Decimal(end) / Decimal(start) - 1) * 100).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        for start, end in flows
    ]
    assert expected == [Decimal("7.731"), Decimal("6.650"), Decimal("6.607")]
    assert [rt.store.get("pricing_terms", term, "eir").value for term in term_ids] == expected


def test_shared_closing_group_old_rate_unavailable_after_sibling_principal_changes(rt, shared_closing_group_loans):
    from los.services.closing_groups import group_cost_shares

    app, borrower, first, second, outside = shared_closing_group_loans
    record_shared_group(rt, app, borrower, first, second)
    term_id = pricing.price(rt, first, TERMS, by=USER)
    outside_term = pricing.price(rt, outside, TERMS, by=USER)
    assert rt.store.get("pricing_terms", term_id, "eir") is not None
    rt.store.set(
        "credit_request",
        second,
        "requested_amount",
        Decimal("350000"),
        source="staff_observed",
        collected_by=USER,
        change_reason="Correct the principal.",
    )
    assert group_cost_shares(rt, first).status == "review"
    result = pricing.assess_current_eir(rt, first)
    assert result.status == "review" and result.eir is None
    assert rt.store.get("pricing_terms", term_id, "eir") is not None  # audit history stays intact
    assert pricing.assess_current_eir(rt, outside).eir == rt.store.get("pricing_terms", outside_term, "eir").value


def test_shared_closing_group_covered_member_has_no_fca_rate(rt, shared_closing_group_loans):
    from los.rules import determinations

    app, borrower, first, second, outside = shared_closing_group_loans
    record_shared_group(rt, app, borrower, first, second)
    pricing.price(rt, first, TERMS, by=USER)
    current = determinations.current(rt.conn, "AR-09", first)
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE determination_id = ?",
        ("2027-03-10", current.determination_id),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, evaluated_at) "
        "VALUES ('AR-09', '1', 'credit_request', ?, 'not_required', '2027-03-10')",
        (first,),
    )
    assessment = pricing.assess_current_eir(rt, first)
    assert assessment.status == "not_available" and assessment.eir is None


def test_shared_closing_group_stale_overview_and_price_hide_old_rate(rt, shared_closing_group_loans):
    from los.operations.applications import get_application, price
    from los.operations.registry import Call

    app, borrower, first, second, outside = shared_closing_group_loans
    record_shared_group(rt, app, borrower, first, second)
    pricing.price(rt, first, TERMS, by=USER)
    rt.store.set(
        "credit_request",
        second,
        "requested_amount",
        Decimal("350000"),
        source="staff_observed",
        collected_by=USER,
        change_reason="Correct the principal.",
    )
    result = get_application(Call(rt=rt, user={"user_id": USER}, path={"application_id": app}))
    row = next(item for item in result["credit_requests"] if item["credit_request_id"] == first)
    assert row["pricing"]["eir"] is None and row["pricing"]["eir_status"] == "review"
    result = price(Call(rt=rt, user={"user_id": USER}, path={"credit_request_id": first}, body={"terms": {}}))
    assert result["eir"] is None and result["eir_status"] == "review"


def test_shared_closing_group_new_snapshot_serializes_review_without_old_rate(rt, shared_closing_group_loans):
    import json

    from los.workflow.closing import write_snapshot

    app, borrower, first, second, outside = shared_closing_group_loans
    record_shared_group(rt, app, borrower, first, second)
    pricing.price(rt, first, TERMS, by=USER)
    rt.conn.execute(
        "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("current-loan", first, rt.clock.now().isoformat(), USER),
    )
    write_snapshot(rt, "current-loan", by=USER)
    current = json.loads(
        rt.conn.execute("SELECT content FROM origination_snapshot WHERE loan_id = ?", ("current-loan",)).fetchone()[0]
    )
    current_row = next(item for item in current["pricing"] if item["credit_request_id"] == first)
    assert current_row["facts"]["eir"] == "7.731" and current_row["eir_fingerprint"]
    assert current_row["eir_shared_costs"] and current_row["eir_group_id"]
    rt.store.set(
        "credit_request",
        second,
        "requested_amount",
        Decimal("350000"),
        source="staff_observed",
        collected_by=USER,
        change_reason="Correct the principal.",
    )
    rt.conn.execute(
        "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("test-loan", first, rt.clock.now().isoformat(), USER),
    )
    write_snapshot(rt, "test-loan", by=USER)
    snapshot = json.loads(
        rt.conn.execute("SELECT content FROM origination_snapshot WHERE loan_id = ?", ("test-loan",)).fetchone()[0]
    )
    row = next(item for item in snapshot["pricing"] if item["credit_request_id"] == first)
    assert row["facts"]["eir"] is None and row["eir_status"] == "review" and row["eir_group_id"]
