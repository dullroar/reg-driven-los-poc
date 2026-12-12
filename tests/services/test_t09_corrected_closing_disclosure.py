"""A corrected CD decision reads the prior disclosure and the actual dated schedule."""

from datetime import date
from decimal import ROUND_HALF_UP
from decimal import Decimal as D

import pytest

from los.calc.closing_disclosure_wait import dated_aprs_for_prepaid_charges
from los.notices.corrected_closing_disclosure import corrected_wait_decision


def test_corrected_closing_disclosure_fee_only_wait_uses_actual_apr_impact():
    schedule = [(date(2027 + ((i + 3) // 12), ((i + 3) % 12) + 1, 1), D("100")) for i in range(12)]
    actual, corresponding = dated_aprs_for_prepaid_charges(
        settlement_on=date(2027, 3, 1),
        principal=D("1000"),
        payments=schedule,
        actual_prepaid_charge=D("150"),
        disclosed_prepaid_charge=D("0"),
    )
    previous = {
        "credit_request_id": "r1",
        "product": "Fixed Rate",
        "prepayment_penalty": False,
        "apr": str(corresponding.quantize(D(".001"), rounding=ROUND_HALF_UP)),
        "finance_charge": "200",
        "prepaid_finance_charge": "0",
        "loan_amount": "1000",
        "settlement_on": "2027-03-01",
        "payments": [(day.isoformat(), str(amount)) for day, amount in schedule],
    }
    current = {
        "credit_request_id": "r1",
        "product": "Fixed Rate",
        "prepayment_penalty": False,
        "finance_charge": "350",
        "prepaid_finance_charge": "150",
        "loan_amount": "1000",
        "settlement_on": "2027-03-01",
        "payments": [(day.isoformat(), str(amount)) for day, amount in schedule],
        "irregular": False,
    }
    result = corrected_wait_decision(previous, current)
    assert result["new_wait_required"]
    assert result["actual_apr"] == actual
    with pytest.raises(ValueError, match="request"):
        corrected_wait_decision(previous, {**current, "credit_request_id": "other"})


def test_corrected_closing_disclosure_product_or_added_penalty_needs_wait_even_with_changed_schedule():
    previous = {"credit_request_id": "r", "product": "Fixed Rate", "prepayment_penalty": False}
    actual = {"credit_request_id": "r", "product": "5/1 Adjustable Rate", "prepayment_penalty": False}
    assert corrected_wait_decision(previous, actual)["new_wait_required"]
    actual.update(product="Fixed Rate", prepayment_penalty=True)
    assert corrected_wait_decision(previous, actual)["new_wait_required"]


def test_corrected_closing_disclosure_snapshot_reconciles_executed_and_t06():
    from los.notices.corrected_closing_disclosure import verified_dated_wait_snapshot

    payments = [(date(2027 + ((i + 3) // 12), ((i + 3) % 12) + 1, 1), D("100")) for i in range(12)]
    apr, _ = dated_aprs_for_prepaid_charges(
        settlement_on=date(2027, 3, 1),
        principal=D("1000"),
        payments=payments,
        actual_prepaid_charge=D("0"),
        disclosed_prepaid_charge=D("0"),
    )
    settlement = {
        "loan_amount": "1000",
        "closing_date": "2027-03-01",
        "disbursement_date": "2027-03-01",
        "product": "Fixed Rate",
        "prepayment_penalty": False,
    }
    projection = {
        "loan_amount": D("1000"),
        "interest_rate": D("7"),
        "principal_and_interest": D("100"),
        "scheduled_payments": [
            {"principal_and_interest": amount, "mortgage_insurance": D("0")} for _, amount in payments
        ],
    }
    executed = {
        "amount": D("1000"),
        "rate": D("7"),
        "payment_amount": D("100"),
        "payment_frequency": "monthly",
        "first_payment_date": payments[0][0],
        "maturity_date": payments[-1][0],
    }
    schedule = {
        "finance_start": "2027-03-01",
        "prepaid_finance_charges": "0",
        "advances": [{"date": "2027-03-01", "gross": "1000", "net": "1000"}],
        "payments": [{"date": day.isoformat(), "amount": str(amount)} for day, amount in payments],
    }
    calc = {
        "finance_charge": "200",
        "amount_financed": "1000",
        "total_of_payments": "1200",
        "total_interest_percentage": "20",
    }
    result = verified_dated_wait_snapshot(
        "r", settlement, projection, executed, schedule, calc, apr.quantize(D(".001"), rounding=ROUND_HALF_UP)
    )
    assert result["credit_request_id"] == "r"
    assert result["finance_charge"] == "200"
    assert result["loan_calculations"] == {
        "amount_financed": "1000.00",
        "finance_charge": "200.00",
        "total_of_payments": "1200.00",
        "apr": str(apr.quantize(D(".001"), rounding=ROUND_HALF_UP)),
        "total_interest_percentage": "20",
    }
    with pytest.raises(ValueError, match="executed"):
        verified_dated_wait_snapshot(
            "r",
            settlement,
            projection,
            {**executed, "amount": D("999")},
            schedule,
            calc,
            apr.quantize(D(".001"), rounding=ROUND_HALF_UP),
        )


def test_corrected_closing_disclosure_selects_verified_prior_notice():
    import hashlib
    import json
    from datetime import UTC, datetime
    from types import SimpleNamespace

    from los.notices.corrected_closing_disclosure import previous_closing_disclosure

    sent = datetime(2027, 3, 1, tzinfo=UTC)
    row = {
        "communication_id": "cd1",
        "sent_at": sent.isoformat(),
        "method": "in_person",
        "content": "stored",
        "content_sha256": hashlib.sha256(b"stored").hexdigest(),
        "data_snapshot": json.dumps({"credit_request_id": "r", "cd_wait_evidence": {"credit_request_id": "r"}}),
    }
    event = SimpleNamespace(
        event_id=1,
        occurred_at=sent,
        recorded_at=sent,
        payload={"communication_ids": ["cd1"], "credit_request_id": "r", "method": "in_person"},
    )
    found, snapshot = previous_closing_disclosure([row], [event], "r", datetime(2027, 3, 2, tzinfo=UTC))
    assert found["communication_id"] == "cd1"
    assert snapshot["cd_wait_evidence"]["credit_request_id"] == "r"
    event.recorded_at = datetime(2027, 3, 3, tzinfo=UTC)
    with pytest.raises(ValueError, match="evidence"):
        previous_closing_disclosure([row], [event], "r", datetime(2027, 3, 2, tzinfo=UTC))
    event.recorded_at = sent
    row["content"] = "changed"
    with pytest.raises(ValueError, match="evidence"):
        previous_closing_disclosure([row], [event], "r", datetime(2027, 3, 2, tzinfo=UTC))


def test_corrected_closing_disclosure_send_records_computed_decision(monkeypatch):
    from datetime import UTC, datetime
    from types import SimpleNamespace

    from los.services import disclosures

    when = datetime(2027, 3, 2, tzinfo=UTC)
    result = {"credit_request_id": "r", "cd_wait_evidence": {"credit_request_id": "r"}}
    monkeypatch.setattr(disclosures.content, "n08_cd_data", lambda *args, **kwargs: result)
    monkeypatch.setattr(disclosures, "recipients_of", lambda *args: ["p"])
    monkeypatch.setattr(disclosures, "events_of", lambda *args: [])
    monkeypatch.setattr(
        "los.notices.corrected_closing_disclosure.previous_closing_disclosure",
        lambda *args: ({"communication_id": "earlier"}, {"cd_wait_evidence": {"credit_request_id": "r"}}),
    )
    monkeypatch.setattr(
        "los.notices.corrected_closing_disclosure.corrected_wait_decision", lambda *args: {"new_wait_required": True}
    )
    captured = {}

    def send(*args, **kwargs):
        captured.update(kwargs)
        return ["new"]

    monkeypatch.setattr(disclosures, "send_notice", send)
    rt = SimpleNamespace(
        conn=SimpleNamespace(execute=lambda *args: SimpleNamespace(fetchall=lambda: [])),
        clock=SimpleNamespace(now=lambda: when),
    )
    assert disclosures.send_closing_disclosure(rt, "app", by="u1", method="in_person") == ["new"]
    assert captured["data"]["correction"] == {"previous_communication_id": "earlier", "new_wait_required": True}
    assert captured["event_details"]["correction"] == captured["data"]["correction"]


def test_corrected_closing_disclosure_uses_mortgage_tolerance_for_fee_only_apr_impact():
    payments = [(date(2027 + ((i + 3) // 12), ((i + 3) % 12) + 1, 1), D("100")) for i in range(12)]
    actual, corresponding = dated_aprs_for_prepaid_charges(
        settlement_on=date(2027, 3, 1),
        principal=D("1000"),
        payments=payments,
        actual_prepaid_charge=D("75"),
        disclosed_prepaid_charge=D("0"),
    )
    assert actual - corresponding > D("0.125")
    common = {
        "credit_request_id": "r",
        "product": "Fixed Rate",
        "prepayment_penalty": False,
        "loan_amount": "1000",
        "settlement_on": "2027-03-01",
        "payments": [(day.isoformat(), str(amount)) for day, amount in payments],
    }
    old = {
        **common,
        "apr": str(corresponding.quantize(D(".001"), rounding=ROUND_HALF_UP)),
        "finance_charge": "200",
        "prepaid_finance_charge": "0",
    }
    new = {**common, "finance_charge": "275", "prepaid_finance_charge": "75", "irregular": False}
    assert corrected_wait_decision(old, new)["new_wait_required"] is False


def test_corrected_closing_disclosure_rejects_unreconciled_payer_allocation_for_apr():
    from los.notices.corrected_closing_disclosure import validate_dated_apr_charge_allocation

    paid = {
        "borrower_at": D("50"),
        "borrower_before": D("0"),
        "seller_at": D("50"),
        "seller_before": D("0"),
        "others": D("0"),
    }
    with pytest.raises(ValueError, match="payer"):
        validate_dated_apr_charge_allocation({"fee_id": "fee", "amount": D("100"), "paid": paid})
    paid.update(borrower_at=D("100"), seller_at=D("0"))
    validate_dated_apr_charge_allocation({"fee_id": "fee", "amount": D("100"), "paid": paid})


def test_corrected_closing_disclosure_changed_rate_uses_actual_dated_schedule():
    payments = [(date(2027 + ((i + 3) // 12), ((i + 3) % 12) + 1, 1), D("100")) for i in range(12)]
    prior_rate, _ = dated_aprs_for_prepaid_charges(
        settlement_on=date(2027, 3, 1),
        principal=D("1000"),
        payments=payments,
        actual_prepaid_charge=D("0"),
        disclosed_prepaid_charge=D("0"),
    )
    common = {
        "credit_request_id": "r",
        "product": "Fixed Rate",
        "prepayment_penalty": False,
        "loan_amount": "1000",
        "settlement_on": "2027-03-01",
        "prepaid_finance_charge": "0",
        "irregular": False,
    }
    old = {
        **common,
        "apr": str(prior_rate.quantize(D(".001"), rounding=ROUND_HALF_UP)),
        "finance_charge": "200",
        "payments": [(day.isoformat(), str(amount)) for day, amount in payments],
    }

    def changed(amount, finance):
        return {**common, "finance_charge": finance, "payments": [(day.isoformat(), amount) for day, _ in payments]}

    assert not corrected_wait_decision(old, changed("100.01", "200.12"))["new_wait_required"]
    assert corrected_wait_decision(old, changed("120", "440"))["new_wait_required"]
    with pytest.raises(ValueError, match="correspond"):
        corrected_wait_decision(old, changed("101", "212"))


def test_corrected_closing_disclosure_changed_settlement_date_uses_actual_dates():
    payments = [(date(2027 + ((i + 3) // 12), ((i + 3) % 12) + 1, 1), D("100")) for i in range(12)]
    prior_rate, _ = dated_aprs_for_prepaid_charges(
        settlement_on=date(2027, 3, 1),
        principal=D("1000"),
        payments=payments,
        actual_prepaid_charge=D("0"),
        disclosed_prepaid_charge=D("0"),
    )
    common = {
        "credit_request_id": "r",
        "product": "Fixed Rate",
        "prepayment_penalty": False,
        "loan_amount": "1000",
        "prepaid_finance_charge": "0",
        "finance_charge": "200",
        "irregular": False,
        "payments": [(day.isoformat(), str(amount)) for day, amount in payments],
    }
    old = {**common, "apr": str(prior_rate.quantize(D(".001"), rounding=ROUND_HALF_UP)), "settlement_on": "2027-03-01"}
    new = {**common, "settlement_on": "2027-03-15"}
    assert corrected_wait_decision(old, new)["new_wait_required"]
