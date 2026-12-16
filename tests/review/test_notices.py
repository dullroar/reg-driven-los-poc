"""Exercise notice mappings with scoped synthetic records and the sealed wire."""

import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from los.notices.send import send_notice
from los.operations.registry import NotFound
from los.review.snapshot import snapshot
from los.services.facts import create_row, record_facts
from los.workflow.events import record_event

APP = "s01-app-1"
REQUEST = "s01-cr-1"
PARTY = "s01-party-1"


@pytest.fixture
def file(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    return seeded_rt


def slots(rt):
    wire = snapshot(rt, APP, REQUEST, "examiner")
    return {item["domain"]: item for item in wire["cases"]}, wire


def record(rt, entity, identity, values):
    record_facts(rt, entity, identity, values, by="u-officer", source="document", change_reason="Synthetic evidence")


def action(rt, kind="deny"):
    decision = create_row(rt, "credit_decision", by="u-officer", parents={"application_id": APP})
    record(rt, "credit_decision", decision, {"decision": kind, "decided_at": rt.clock.now()})
    record_event(
        rt,
        APP,
        "EV-10",
        by="u-officer",
        payload={
            "decision_id": decision,
            "decision": kind,
            "approved_request_ids": [REQUEST],
            "primary_applicant_ids": [PARTY],
        },
    )
    return decision


def notice(rt, decision, *, linked=True):
    return send_notice(
        rt,
        APP,
        "N-01",
        recipient_party_ids=[PARTY],
        method="us_mail",
        by="u-officer",
        data={
            "creditor_name": "Fictional lender",
            "creditor_address": "Example address",
            "action_statement": "Denied.",
            "reasons": [],
            "ecoa_agency_name_address": "Agency",
            "review_request_days": 30,
            "consumer_report": None,
        },
        event_details={"decision_id": decision if linked else "other-decision", "decision": "deny"},
    )


@pytest.mark.parametrize("linked", [False, True])
def test_ecoa_and_fcra_action_use_current_decision_and_bound_notice(file, linked):
    before, _ = slots(file)
    assert before["ecoa"]["state"] == before["fcra"]["state"] == "not_run"
    decision = action(file)
    empty, _ = slots(file)
    assert empty["ecoa"]["case"]["decision_type"] == "denied"
    assert "notice" not in empty["ecoa"]["case"]
    assert "action_communicated_date" not in empty["fcra"]["case"]
    notice(file, decision, linked=linked)
    result, wire = slots(file)
    if linked:
        assert result["ecoa"]["case"]["notice"] == {"sent": True, "date": "2027-03-01"}
        assert result["fcra"]["case"]["action_communicated_date"] == "2027-03-01"
    else:
        assert "notice" not in result["ecoa"]["case"]
        assert "action_communicated_date" not in result["fcra"]["case"]
    assert result["fcra"]["case"]["applicant_is_consumer"] is True
    for field in ("consumer_report_used", "score", "notice_contents"):
        assert field not in result["fcra"]["case"]
    assert all(e["request_ref"] == wire["request_ref"] for e in wire["evidence"] if e["domain"] in {"ecoa", "fcra"})
    assert PARTY not in repr(wire)
    if linked:
        record(file, "credit_decision", decision, {"decided_at": file.clock.now() - timedelta(minutes=1)})
        inconsistent, _ = slots(file)
        assert "notice" not in inconsistent["ecoa"]["case"]
        assert "action_communicated_date" not in inconsistent["fcra"]["case"]
    action(file)
    changed, _ = slots(file)
    assert changed["ecoa"]["state"] == changed["fcra"]["state"] == "not_run"


def test_foreign_request_does_not_receive_notice_facts(file):
    action(file)
    other_app = create_row(file, "application", by="u-officer")
    other = create_row(file, "credit_request", by="u-officer", parents={"application_id": other_app})
    record(file, "credit_request", other, {"requested_amount": Decimal("1000.00")})
    with pytest.raises(NotFound):
        snapshot(file, APP, other, "examiner")
    foreign = snapshot(file, other_app, other, "examiner")
    for domain in ("ecoa", "fcra", "esign", "vmi"):
        assert next(item for item in foreign["cases"] if item["domain"] == domain)["state"] == "not_run"


def booked_mortgage(rt):
    from los.workflow.events import TRID_ELEMENTS, record_trid_element
    from los.workflow.terms import record_terms

    for element in TRID_ELEMENTS:
        record_trid_element(rt, APP, element, by="u-officer")
    pricing = create_row(rt, "pricing_terms", by="u-officer", parents={"credit_request_id": REQUEST})
    record(rt, "pricing_terms", pricing, {"rate_type": "fixed", "rate_set_date": date(2026, 12, 10)})
    rt.store.set("pricing_terms", pricing, "apr", Decimal("9.000"), source="system_derived", collected_by="u-officer")
    record_terms(
        rt,
        REQUEST,
        "executed",
        {
            "amount": "250000.00",
            "rate": "9.000",
            "maturity_date": "2057-03-01",
            "first_payment_date": "2027-04-01",
            "accrual_basis": "actual_365",
            "payment_frequency": "monthly",
            "payment_amount": "1000.00",
        },
        by="u-officer",
    )
    loan = create_row(rt, "loan", by="u-officer", parents={"credit_request_id": REQUEST})
    record(rt, "loan", loan, {"consummated_at": rt.clock.now()})
    record_event(rt, APP, "EV-16", by="u-officer", occurred_at=rt.clock.now())
    return loan


def test_vmi_scoped_dwelling_stays_distinct_from_monitoring_answers(file):
    before, _ = slots(file)
    assert before["vmi"]["state"] == "not_run"
    booked_mortgage(file)
    mapped, wire = slots(file)
    assert wire["version"] == "1.1"
    vmi = mapped["vmi"]
    assert vmi["state"] == "ready"
    assert vmi["case"]["secured_by_dwelling"] is True
    assert vmi["case"]["principal_residence"] is True
    assert vmi["case"]["dwelling_units"] == 1
    assert "supplement" not in vmi
    assert "applicant_natural_person" not in vmi["case"]
    assert "primarily_purchase_or_refinance" not in vmi["case"]
    for name in ("race", "ethnicity", "sex", "monitoring"):
        assert name not in repr(vmi).lower()
    record(file, "collateral", "s01-col-1", {"occupancy": "investment"})
    changed, _ = slots(file)
    assert changed["vmi"]["state"] == "not_run"


@pytest.mark.parametrize("notice_scope", ["N-08-LE", "N-08-CD"])
def test_esign_actual_electronic_notice_keeps_withdrawal_dates_separate(rt, monkeypatch, notice_scope):
    from los.notices import content
    from los.notices.send import record_electronic_evidence
    from los.workflow.events import TRID_ELEMENTS, record_trid_element
    from los.workflow.terms import record_terms
    from tests.services.test_disclosures import build_disclosure_test_application, prepare_loan_estimate_fixed_app

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    rt = prepare_loan_estimate_fixed_app(build_disclosure_test_application(rt))
    app, request, party = "APP1", "CR1", "P1"
    record(rt, "party", party, {"party_kind": "individual"})
    record(rt, "collateral", "COL1", {"collateral_type": "dwelling_1_4"})
    for element in TRID_ELEMENTS:
        record_trid_element(rt, app, element, by="u-officer")
    now = rt.clock.now()

    def electronic(kind, when, value):
        return record_electronic_evidence(
            rt, app, party, kind, when, {"reference": "Synthetic", **value}, by="u-officer"
        )

    electronic("agreement", now - timedelta(hours=4), {})
    electronic("delivery", now - timedelta(hours=3), {"notice_id": "N-08-LE", "retainable": True, "form": "pdf"})
    electronic(
        "consumer_consent",
        now - timedelta(hours=2),
        {
            "disclosures_at": (now - timedelta(hours=3)).isoformat(),
            "hardware_statement_at": (now - timedelta(hours=3)).isoformat(),
            "confirmation_at": (now - timedelta(hours=1)).isoformat(),
            "affirmative": True,
            "electronic_confirmation": True,
            "access_demonstrated": True,
            "required_statement_complete": True,
            "hardware_statement_complete": True,
            "notice_ids": ["N-08-LE"],
            "form": "pdf",
        },
    )
    rt.clock.set(now + timedelta(hours=1))
    send_notice(
        rt,
        app,
        "N-08-LE",
        recipient_party_ids=[party],
        method="electronic",
        by="u-officer",
        data=content.n08_le_data(rt, app, request),
    )
    record_terms(
        rt,
        request,
        "executed",
        {
            "amount": "1200.00",
            "rate": "0",
            "maturity_date": "2029-04-01",
            "first_payment_date": "2027-04-01",
            "accrual_basis": "actual_365",
            "payment_frequency": "monthly",
            "payment_amount": "50.00",
        },
        by="u-officer",
    )
    loan = create_row(rt, "loan", by="u-officer", parents={"credit_request_id": request})
    record(rt, "loan", loan, {"consummated_at": rt.clock.now()})
    record_event(rt, app, "EV-16", by="u-officer", occurred_at=rt.clock.now())
    wire = snapshot(rt, app, request, "examiner")
    slot = next(x for x in wire["cases"] if x["domain"] == "esign")
    assert slot["state"] == "ready"
    assert slot["case"]["recipient_is_individual"] is True
    assert slot["case"]["consent"]["affirmative"] is True
    assert "withdrawal" not in slot["case"]
    received = rt.clock.now() + timedelta(minutes=5)
    effective = received + timedelta(minutes=3)
    rt.clock.set(effective + timedelta(minutes=2))
    electronic(
        "withdrawal",
        received,
        {"notice_ids": [notice_scope], "received_at": received.isoformat(), "effective_at": effective.isoformat()},
    )
    changed = snapshot(rt, app, request, "examiner")
    esign = next(x for x in changed["cases"] if x["domain"] == "esign")
    if notice_scope == "N-08-CD":
        assert "withdrawal" not in esign["case"]
        return
    assert esign["case"]["withdrawal"] == {
        "withdrew": True,
        "received_date": "2027-03-01",
        "effective_date": "2027-03-01",
    }
    assert not {"received_at", "effective_at", "received_time", "effective_time"} & esign["case"]["withdrawal"].keys()
    receipt = next(
        e for e in changed["evidence"] if e["domain"] == "esign" and e["field"] == "/withdrawal/received_date"
    )
    effect = next(
        e for e in changed["evidence"] if e["domain"] == "esign" and e["field"] == "/withdrawal/effective_date"
    )
    assert receipt["effective_at"] != effect["effective_at"]


def test_fcra_actual_per_consumer_receipts_never_export_scores(rt, monkeypatch):
    from los.deadlines.score_duties import active_duties
    from los.notices.send import record_receipt
    from los.services.score_notice_basis import record_basis
    from tests.deadlines.test_score_duty_regression import _deliver, _outcome, _setup

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    _setup(rt)
    _outcome(rt, "R", "score_disclosure_exception")
    for person in ("P1", "P2"):
        record_basis(
            rt,
            "A",
            "R",
            person,
            {
                "route": "d",
                "report_id": f"REPORT-{person}",
                "score_id": f"SCORE-{person}",
                "provider": "Bureau",
            },
            by="u-officer",
        )
    record_event(rt, "A", "determinations_changed", by="u-officer")
    record(rt, "application", "A", {"received_at": rt.clock.now()})
    decision = create_row(rt, "credit_decision", by="u-officer", parents={"application_id": "A"})
    record(rt, "credit_decision", decision, {"decision": "deny", "decided_at": rt.clock.now()})
    record_event(
        rt,
        "A",
        "EV-10",
        by="u-officer",
        payload={
            "decision_id": decision,
            "decision": "deny",
            "approved_request_ids": ["R"],
            "primary_applicant_ids": ["P1", "P2"],
        },
    )
    send_notice(
        rt,
        "A",
        "N-01",
        recipient_party_ids=["P1", "P2"],
        method="us_mail",
        by="u-officer",
        data={
            "creditor_name": "Fictional lender",
            "creditor_address": "Example address",
            "action_statement": "Denied.",
            "reasons": [],
            "ecoa_agency_name_address": "Agency",
            "review_request_days": 30,
            "consumer_report": None,
        },
        event_details={"decision_id": decision, "decision": "deny"},
    )
    duties = {d.party_id: d for d in active_duties(rt, "A") if d.request_id == "R"}
    assert set(duties) == {"P1", "P2"}
    sent = _deliver(rt, duties["P1"])
    before = snapshot(rt, "A", "R", "examiner")
    fcra = next(x for x in before["cases"] if x["domain"] == "fcra")["case"]
    assert fcra["action_communicated_date"] == "2027-03-01"
    assert len(fcra["consumers"]) == 2 and all("notice_received" not in person for person in fcra["consumers"])
    record_receipt(rt, sent[0], rt.clock.now(), "actual", by="u-officer", note="Synthetic actual receipt")
    sent2 = _deliver(rt, duties["P2"])
    record_receipt(rt, sent2[0], rt.clock.now(), "presumed", by="u-officer")
    wire = snapshot(rt, "A", "R", "examiner")
    fcra = next(x for x in wire["cases"] if x["domain"] == "fcra")["case"]
    assert sum(c.get("notice_received") is True for c in fcra["consumers"]) == 1
    assert sum("notice_received" not in c for c in fcra["consumers"]) == 1
    assert all(item not in repr(wire) for item in ("REPORT-P1", "SCORE-P1", "Person P1"))
    assert sum(e["field"].endswith("/notice_received") for e in wire["evidence"] if e["domain"] == "fcra") == 1


def test_ecoa_does_not_mark_joint_notice_complete_for_one_recipient(rt, monkeypatch):
    from tests.deadlines.test_score_duty_regression import _setup

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    _setup(rt)
    record(rt, "application", "A", {"received_at": rt.clock.now()})
    decision = create_row(rt, "credit_decision", by="u-officer", parents={"application_id": "A"})
    record(rt, "credit_decision", decision, {"decision": "deny", "decided_at": rt.clock.now()})
    record_event(
        rt,
        "A",
        "EV-10",
        by="u-officer",
        payload={
            "decision_id": decision,
            "decision": "deny",
            "approved_request_ids": ["R"],
            "primary_applicant_ids": ["P1", "P2"],
        },
    )
    send_notice(
        rt,
        "A",
        "N-01",
        recipient_party_ids=["P1"],
        method="us_mail",
        by="u-officer",
        data={
            "creditor_name": "Fictional lender",
            "creditor_address": "Example address",
            "action_statement": "Denied.",
            "reasons": [],
            "ecoa_agency_name_address": "Agency",
            "review_request_days": 30,
            "consumer_report": None,
        },
        event_details={"decision_id": decision, "decision": "deny"},
    )
    wire = snapshot(rt, "A", "R", "examiner")
    cases = {x["domain"]: x for x in wire["cases"]}
    assert cases["ecoa"]["case"]["decision_type"] == "denied"
    assert "notice" not in cases["ecoa"]["case"]
    assert "action_communicated_date" not in cases["fcra"]["case"]


def test_ecoa_valuation_authority_is_pinned_but_not_in_native_11():
    root = Path(__file__).resolve().parents[2]
    index = json.loads((root / "suite_data/authorities/index.json").read_text())
    source = next(row for row in index["requests"] if row["request_id"] == "reg-b-1002-14")
    assert source["status"] == "acquired"
    assert source["citation"] == "12 CFR 1002.14"
    assert source["sha256"] == index["aliases"]["reg-b-1002-14"]
    assert source["issue_date"] == "unknown" and source["legal_effective_date"] == "unknown"
    native = json.loads((root / "suite_data/contracts/native/ecoa.json").read_text())
    assert not any("appraisal" in key or "valuation" in key for key in native["properties"])
