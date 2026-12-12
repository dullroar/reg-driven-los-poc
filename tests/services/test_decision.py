"""Decision services: decide, the notice of action, its receipt, and the answer to a counteroffer or a commitment."""

import hashlib
import json
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from los.deadlines.engine import deadlines_of
from los.errors import ControlError, FactError, WorkflowError
from los.notices.render import notice_of_action_data, render
from los.notices.send import record_receipt
from los.rules import determinations
from los.rules.engine import run_rules
from los.services import credit_bureau, review, underwriting
from los.services import decision as service
from los.workflow.events import events_of
from los.workflow.states import status_of
from tests.organization_support import assign_office

pytestmark = pytest.mark.spec("061", "094")

APP = "APP1"
REQUEST = "CR1"
ADDRESS = "100 Example Road, Sampletown, ST 00000"
APPROVER = "u-appr1"
REVIEWER = "u-uw1"
METHOD = "us_mail"


def row(rt, table, row_id, **parents):
    names = ["id", *parents, "created_at", "created_by"]
    values = [row_id, *parents.values(), rt.clock.now().isoformat(), "setup"]
    rt.conn.execute(f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})", values)


def fact(rt, entity, entity_id, attribute, value, source="applicant_stated"):
    rt.store.set(entity, entity_id, attribute, value, source=source, collected_by="setup", change_reason="setup")


def determine(rt, rule_id, subject_id, outcome, **details):
    rt.conn.execute(
        "UPDATE determination SET superseded_at = 'x' WHERE rule_id = ? AND subject_id = ?", (rule_id, subject_id)
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, missing_facts,"
        " facts_read, params_read, outcomes_read, rationale, cites, evaluated_at)"
        " VALUES (?, '1', 'x', ?, ?, ?, '[]', '{}', '{}', '{}', '', '[]', ?)",
        (rule_id, subject_id, outcome, json.dumps(details), rt.clock.now().isoformat()),
    )


@pytest.fixture
def drt(rt):
    """An application in underwriting that meets the gate G-03, with two primary applicants."""
    for user_id, role in [("u-officer", "loan_officer"), (REVIEWER, "underwriter"), (APPROVER, "approver")]:
        rt.conn.execute(
            "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
            (user_id, user_id, json.dumps([role])),
        )
    rt.conn.execute(
        "INSERT INTO parameter (parameter, scope, value, type, unit, effective_from, mark, source, decision,"
        " approved_by, approved_at) VALUES ('institution_address', 'institution', ?, 'Text', '', '2026-01-01', 'P',"
        " 'test', '', 'u2', ?)",
        (ADDRESS, rt.clock.now().isoformat()),
    )
    row(rt, "application", APP)
    for party, link in (("P1", "AP1"), ("P2", "AP2")):
        row(rt, "party", party)
        row(rt, "application_party", link, application_id=APP, party_id=party)
        fact(rt, "application_party", link, "liability", "primary")
        fact(rt, "application_party", link, "role", "applicant" if party == "P1" else "co_applicant")
    fact(rt, "application", APP, "received_at", rt.clock.now())
    fact(
        rt,
        "application",
        APP,
        "joint_intent_evidence",
        {
            "method": "signed_joint_application_form",
            "date": rt.clock.today().isoformat(),
            "applicant_party_ids": ["P1", "P2"],
            "reference": "DOC-JOINT",
        },
        source="document",
    )
    row(rt, "credit_request", REQUEST, application_id=APP)
    row(rt, "pricing_terms", "PT1", credit_request_id=REQUEST)
    fact(rt, "credit_request", REQUEST, "requested_amount", Decimal("400000.00"))
    fact(rt, "credit_request", REQUEST, "maturity_date", date(2037, 3, 1))
    fact(rt, "credit_request", REQUEST, "first_payment_date", date(2027, 4, 1))
    fact(rt, "credit_request", REQUEST, "payment_frequency", "monthly")
    fact(rt, "pricing_terms", "PT1", "note_rate", Decimal("5.250"))
    fact(rt, "pricing_terms", "PT1", "accrual_basis", "actual_365")
    fact(rt, "application", APP, "status", "underwriting", source="system_derived")
    determine(rt, "AR-10", APP, "farmer_rancher_aquatic")
    determine(rt, "AR-11", APP, "full_time")
    determine(rt, "AR-12", APP, "in_territory", record_on_file=True)
    determine(rt, "AR-15", APP, "within_limit")
    determine(rt, "AR-17", APP, "not_required")
    for party in ("P1", "P2"):
        fact(rt, "party", party, "identity_verification", {"method": "id", "result": "verified"})
        fact(rt, "party", party, "alert_status", "none")
    assign_office(rt, APP)
    return rt


def deny(rt):
    return service.decide(rt, APP, "deny", by=APPROVER, risk_rating=5, adverse_reasons=["credit_history"])


def counteroffer(rt, decision="counteroffer"):
    return service.decide(
        rt,
        APP,
        decision,
        by=APPROVER,
        risk_rating=5,
        adverse_reasons=["credit_history"],
        counteroffer_terms={REQUEST: {"amount": "300000.00", "payment_amount": "2000.00"}},
        counteroffer_expires_at=date(2027, 4, 1),
    )


def review_reasons(rt, decision_id):
    fact(rt, "credit_decision", decision_id, "reasons_reviewed_by", [REVIEWER], source="staff_observed")


def comms(rt, notice_id="N-01"):
    rows = rt.conn.execute(
        "SELECT recipient_party_id, is_copy, received_at FROM communication WHERE template_id = ? ORDER BY rowid",
        (notice_id,),
    )
    return [tuple(r) for r in rows.fetchall()]


def test_decide_records_the_decision_and_moves_the_state(drt):
    decision_id = deny(drt)
    assert status_of(drt, APP) == "denied"
    assert drt.store.get("credit_decision", decision_id, "decision").value == "deny"


def file_unmet_standard(rt, *, with_exception):
    underwriting.record_standards(rt, APP, [{"standard": "dscr", "met": False}], by=REVIEWER)
    if with_exception:
        add_exception(rt)


def add_exception(rt):
    underwriting.add_exception(rt, APP, standard="dscr", compensating_factors="Large cash reserve.", by=REVIEWER)


@pytest.mark.spec("G-03", "CD-1")
def test_a_denial_does_not_need_an_exception_for_a_standard_on_file(drt):
    file_unmet_standard(drt, with_exception=False)
    decision_id = deny(drt)
    assert status_of(drt, APP) == "denied"
    results = drt.store.get("credit_decision", decision_id, "underwriting_standard_results").value
    assert [(item["standard"], item["met"]) for item in results] == [("dscr", False)]


@pytest.mark.spec("G-03", "CD-1")
def test_a_denial_does_not_approve_an_exception_on_file(drt):
    file_unmet_standard(drt, with_exception=True)
    drt.conn.execute("UPDATE delegation SET can_approve_exceptions = 0")
    decision_id = deny(drt)
    assert drt.store.get("credit_decision", decision_id, "exceptions") is None


@pytest.mark.spec("CD-1")
def test_an_offer_needs_an_exception_for_a_standard_on_file(drt):
    file_unmet_standard(drt, with_exception=False)
    with pytest.raises(ControlError) as refused:
        counteroffer(drt)
    assert "CD-1" in refused.value.spec_ids
    add_exception(drt)
    decision_id = counteroffer(drt)
    exceptions = drt.store.get("credit_decision", decision_id, "exceptions").value
    assert [(item["standard"], item["approved_by"]) for item in exceptions] == [("dscr", APPROVER)]


def test_an_adverse_notice_is_blocked_by_gate_g04_until_the_reasons_are_reviewed(drt):
    decision_id = deny(drt)
    with pytest.raises(ControlError, match="G-04"):
        service.send_notice_of_action(drt, APP, decision_id, by=APPROVER, method=METHOD)
    assert comms(drt) == []
    review_reasons(drt, decision_id)
    ids = service.send_notice_of_action(drt, APP, decision_id, by=APPROVER, method=METHOD)
    assert len(ids) == 2
    assert comms(drt) == [("P1", 0, None), ("P2", 1, None)]


def test_an_approval_notice_needs_no_reasons_and_no_gate_g04(drt):
    decision_id = service.decide(
        drt, APP, "approve", by=APPROVER, risk_rating=5, approved_terms={REQUEST: {"payment_amount": "2500.00"}}
    )
    ids = service.send_notice_of_action(drt, APP, decision_id, by=APPROVER, method=METHOD)
    assert len(ids) == 2


def test_a_decision_of_another_application_is_refused(drt):
    with pytest.raises(FactError):
        service.send_notice_of_action(drt, APP, "nothing", by=APPROVER, method=METHOD)


@pytest.mark.spec("AT-16", "079")
def test_the_receipt_of_n01_starts_the_review_window(drt):
    decision_id = deny(drt)
    review_reasons(drt, decision_id)
    service.send_notice_of_action(drt, APP, decision_id, by=APPROVER, method=METHOD)
    service.record_notice_receipt(drt, APP, date(2027, 4, 5), by=APPROVER)
    receipts = [e for e in events_of(drt, APP, "EV-11") if "received_at" in e.payload]
    assert len(receipts) == 1
    assert receipts[0].payload["received_at"].startswith("2027-04-05")
    assert comms(drt)[0][2] is not None
    assert review.request_review(drt, APP, date(2027, 5, 5), by=APPROVER).timely
    assert status_of(drt, APP) == "under_review"


def test_the_receipt_is_recorded_once(drt):
    decision_id = deny(drt)
    review_reasons(drt, decision_id)
    service.send_notice_of_action(drt, APP, decision_id, by=APPROVER, method=METHOD)
    service.record_notice_receipt(drt, APP, date(2027, 4, 5), by=APPROVER)
    with pytest.raises(FactError):
        service.record_notice_receipt(drt, APP, date(2027, 4, 6), by=APPROVER)


@pytest.mark.spec("063")
def test_a_counteroffer_notice_starts_dl10_and_acceptance_approves_the_terms(drt):
    decision_id = counteroffer(drt)
    assert status_of(drt, APP) == "counter_offered"
    review_reasons(drt, decision_id)
    ids = service.send_notice_of_action(drt, APP, decision_id, by=APPROVER, method=METHOD)
    (send,) = [e for e in events_of(drt, APP, "EV-11") if e.payload.get("decision_id") == decision_id]
    (trigger,) = events_of(drt, APP, "counteroffer_notified")
    (deadline,) = [d for d in deadlines_of(drt, APP) if d.deadline_rule_id == "DL-10"]
    assert send.payload["communication_ids"] == trigger.payload["communication_ids"] == ids
    assert trigger.payload["decision_id"] == decision_id
    assert (deadline.status, deadline.trigger_event_id, deadline.satisfied_by_event_id) == (
        "met",
        trigger.event_id,
        send.event_id,
    )
    service.accept_counteroffer(drt, APP, by=APPROVER)
    assert status_of(drt, APP) == "approved"
    assert [d.status for d in deadlines_of(drt, APP) if d.deadline_rule_id == "DL-10"] == ["met"]
    stage = drt.conn.execute("SELECT stage, amount FROM term_set WHERE credit_request_id = ?", (REQUEST,)).fetchall()
    assert [(r["stage"], r["amount"]) for r in stage] == [("approved", "300000.00")]
    assert drt.store.get("credit_request", REQUEST, "approved_amount").value == Decimal("300000.00")


@pytest.mark.spec("WF-3", "063")
def test_a_reduced_approval_counteroffer_can_be_accepted(drt):
    decision_id = counteroffer(drt, "approve_reduced")
    review_reasons(drt, decision_id)
    ids = service.send_notice_of_action(drt, APP, decision_id, by=APPROVER, method=METHOD)
    (send,) = [e for e in events_of(drt, APP, "EV-11") if e.payload.get("decision_id") == decision_id]
    (trigger,) = events_of(drt, APP, "counteroffer_notified")
    (deadline,) = [d for d in deadlines_of(drt, APP) if d.deadline_rule_id == "DL-10"]
    assert send.payload["communication_ids"] == trigger.payload["communication_ids"] == ids
    assert trigger.payload["decision_id"] == decision_id
    assert (deadline.status, deadline.trigger_event_id, deadline.satisfied_by_event_id) == (
        "met",
        trigger.event_id,
        send.event_id,
    )
    assert service.accept_counteroffer(drt, APP, by=APPROVER).payload["decision_id"] == decision_id
    assert status_of(drt, APP) == "approved"


@pytest.mark.spec("063")
def test_counteroffer_cannot_be_accepted_after_expiry(drt):
    counteroffer(drt)
    with pytest.raises(WorkflowError, match="expired"):
        service.accept_counteroffer(drt, APP, by=APPROVER, accepted_at=datetime(2027, 4, 2, 12, tzinfo=UTC))
    assert events_of(drt, APP, "counteroffer_accepted") == []
    assert status_of(drt, APP) == "counter_offered"


def test_a_refused_counteroffer_denies_the_application(drt):
    counteroffer(drt)
    service.reject_counteroffer(drt, APP, by=APPROVER)
    assert status_of(drt, APP) == "denied"


def test_a_counteroffer_answer_needs_the_state_counter_offered(drt):
    with pytest.raises(WorkflowError):
        service.accept_counteroffer(drt, APP, by=APPROVER)
    with pytest.raises(WorkflowError):
        service.reject_counteroffer(drt, APP, by=APPROVER)


def approve(rt):
    return service.decide(
        rt, APP, "approve", by=APPROVER, risk_rating=5, approved_terms={REQUEST: {"payment_amount": "2500.00"}}
    )


def test_an_accepted_commitment_goes_to_closing_preparation(drt):
    approve(drt)
    service.accept_commitment(drt, APP, by=APPROVER)
    assert status_of(drt, APP) == "closing_prep"


def test_a_commitment_that_is_not_accepted_ends_the_application(drt):
    approve(drt)
    service.commitment_not_accepted(drt, APP, by=APPROVER)
    assert status_of(drt, APP) == "approved_not_accepted"
    assert drt.store.get("application", APP, "action_taken").value == "approved_not_accepted"
    with pytest.raises(WorkflowError):
        service.accept_commitment(drt, APP, by=APPROVER)


def report(rt, report_id, score_id, party, score):
    row(rt, "credit_report", report_id, party_id=party)
    row(rt, "credit_score", score_id, credit_report_id=report_id)
    for name, value in (
        ("cra_name", f"Bureau {report_id}"),
        ("cra_address", "1 Bureau Way"),
        ("cra_phone", "800-555-0100"),
    ):
        fact(rt, "credit_report", report_id, name, value, source="third_party")
    fact(rt, "credit_report", report_id, "used_in_decision", "Unknown", source="third_party")
    for name, value in (
        ("score", score),
        ("model_name", "Sample Model"),
        ("range_low", 300),
        ("range_high", 850),
        ("score_date", date(2027, 3, 1)),
        ("key_factors", ["High balances"]),
    ):
        fact(rt, "credit_score", score_id, name, value, source="third_party")


def deny_with(rt, report_ids):
    return service.decide(
        rt, APP, "deny", by=APPROVER, risk_rating=5, adverse_reasons=["credit_history"], credit_report_ids=report_ids
    )


@pytest.mark.spec("173", "AR-17", "N-01")
def test_adverse_notice_sends_each_person_only_their_scores_and_tracks_receipts(drt):
    report(drt, "R1", "S1", "P1", 640)
    report(drt, "R2", "S2", "P2", 701)
    fact(drt, "credit_report", "R2", "used_in_decision", True, source="third_party")
    decision_id = service.decide(
        drt,
        APP,
        "deny",
        by=APPROVER,
        risk_rating=5,
        adverse_reasons=["credit_history"],
        credit_report_ids=["R1"],
        credit_score_ids_by_report={"R1": ["S1"], "R2": ["S2"]},
    )
    review_reasons(drt, decision_id)
    ids = service.send_notice_of_action(drt, APP, decision_id, by=APPROVER, method=METHOD)
    rows = drt.conn.execute("SELECT * FROM communication WHERE template_id = 'N-01' ORDER BY rowid").fetchall()
    assert [row["communication_id"] for row in rows] == ids
    assert [row["recipient_party_id"] for row in rows] == ["P1", "P2"]
    assert "Credit score: 640" in rows[0]["content"] and "Credit score: 701" not in rows[0]["content"]
    assert "Credit score: 701" in rows[1]["content"] and "Credit score: 640" not in rows[1]["content"]
    for row in rows:
        assert row["content_sha256"] == hashlib.sha256(row["content"].encode()).hexdigest()
        snapshot = json.loads(row["data_snapshot"])
        assert str(701 if row["recipient_party_id"] == "P1" else 640) not in json.dumps(snapshot)
    service.record_notice_receipt(drt, APP, date(2027, 4, 5), by=APPROVER)
    record_receipt(drt, ids[1], datetime(2027, 4, 6, 12, tzinfo=UTC), "actual", by=APPROVER)
    receipts = [event for event in events_of(drt, APP, "EV-11") if "received_at" in event.payload]
    assert len(receipts) == 1
    assert receipts[0].payload["communication_id"] == ids[0]
    assert all(row[2] is not None for row in comms(drt))
    retry_ids = service.send_notice_of_action(drt, APP, decision_id, by=APPROVER, method=METHOD)
    retry = drt.conn.execute(
        "SELECT recipient_party_id, content FROM communication WHERE communication_id IN (?, ?) ORDER BY rowid",
        retry_ids,
    ).fetchall()
    assert [row["recipient_party_id"] for row in retry] == ["P1", "P2"]
    assert "701" not in retry[0]["content"] and "640" not in retry[1]["content"]
    assert len([event for event in events_of(drt, APP, "EV-11") if "received_at" in event.payload]) == 1


def test_no_communication_is_stored_if_a_recipient_cannot_be_rendered(drt, monkeypatch):
    decision_id = deny(drt)
    review_reasons(drt, decision_id)
    original = service.notice_of_action_data

    def build(rt, application_id, decision, *, recipient_party_id):
        if recipient_party_id == "P2":
            raise ControlError("Review this recipient.")
        return original(rt, application_id, decision, recipient_party_id=recipient_party_id)

    monkeypatch.setattr(service, "notice_of_action_data", build)
    with pytest.raises(ControlError, match="Review this recipient"):
        service.send_notice_of_action(drt, APP, decision_id, by=APPROVER, method=METHOD)
    assert comms(drt) == []


@pytest.mark.spec("173", "AR-17", "N-01")
def test_a_decision_with_one_of_two_reports_gives_n01_with_one_score(drt):
    report(drt, "R1", "S1", "P1", 640)
    report(drt, "R2", "S2", "P2", 701)
    fact(drt, "credit_report", "R1", "used_in_decision", False, source="third_party")
    decision_id = service.decide(
        drt,
        APP,
        "deny",
        by=APPROVER,
        risk_rating=5,
        adverse_reasons=["credit_history"],
        credit_report_ids=["R2"],
        credit_score_ids_by_report={"R2": ["S2"]},
    )
    used = drt.store.get("credit_decision", decision_id, "credit_reports_used").value
    assert used == [
        {"credit_report_id": "R2", "credit_score_ids": ["S2"], "report_use_named": True, "score_use_complete": True}
    ]
    assert drt.store.get("credit_report", "R2", "used_in_decision").value is True
    assert drt.store.get("credit_report", "R1", "used_in_decision").value is False
    data = notice_of_action_data(drt, APP, decision_id, recipient_party_id="P2")
    assert [s["score"] for r in data["consumer_report"]["reports"] for s in r["scores"]] == [701]
    text = render("N-01", data).text
    assert "Credit score: 701" in text and "Credit score: 640" not in text


@pytest.mark.spec("173", "AR-17")
@pytest.mark.parametrize("report_ids", [["nothing"], ["R1", "R1"], ["R9"], [7]])
def test_a_decision_refuses_a_report_that_is_not_of_a_party_before_any_write(drt, report_ids):
    report(drt, "R1", "S1", "P1", 640)
    row(drt, "party", "P9")
    report(drt, "R9", "S9", "P9", 700)
    with pytest.raises(FactError):
        deny_with(drt, report_ids)
    assert drt.conn.execute("SELECT COUNT(*) FROM credit_decision").fetchone()[0] == 0
    assert drt.store.get("credit_report", "R1", "used_in_decision").value == "Unknown"


@pytest.mark.spec("173", "AR-17")
def test_score_declaration_does_not_mark_a_report_used(drt):
    report(drt, "R1", "S1", "P1", 640)
    report(drt, "R2", "S2", "P2", 701)
    fact(drt, "credit_report", "R2", "used_in_decision", True, source="third_party")
    decision_id = service.decide(
        drt,
        APP,
        "deny",
        by=APPROVER,
        risk_rating=5,
        adverse_reasons=["credit_history"],
        credit_report_ids=["R1"],
        credit_score_ids_by_report={"R1": ["S1"], "R2": []},
    )
    entries = stored(drt, decision_id, "credit_reports_used")
    assert entries[1] == {
        "credit_report_id": "R2",
        "credit_score_ids": [],
        "report_use_named": False,
        "score_use_complete": True,
    }
    assert drt.store.get("credit_report", "R2", "used_in_decision").value is True
    assert determinations.current(drt.conn, "AR-17", APP).details["credit_report_ids"] == ["R1", "R2"]


def test_score_declaration_refuses_a_score_from_another_report(drt):
    report(drt, "R1", "S1", "P1", 640)
    report(drt, "R2", "S2", "P2", 701)
    with pytest.raises(FactError):
        service.decide(
            drt,
            APP,
            "deny",
            by=APPROVER,
            risk_rating=5,
            adverse_reasons=["credit_history"],
            credit_report_ids=["R1"],
            credit_score_ids_by_report={"R1": ["S2"]},
        )
    assert drt.conn.execute("SELECT COUNT(*) FROM credit_decision").fetchone()[0] == 0


def scored_file(rt, *tax_ids, amount="200000.00"):
    """Make P1 and P2 individual borrowers with a report of the fictional bureau. Return the report IDs."""
    fact(rt, "credit_request", REQUEST, "requested_amount", Decimal(amount))
    reports = []
    for party, tax_id in zip(("P1", "P2"), tax_ids, strict=True):
        link = f"AP{party[1:]}"
        fact(rt, "application_party", link, "role", "applicant" if party == "P1" else "co_applicant")
        fact(rt, "party", party, "party_kind", "individual")
        fact(rt, "party", party, "tax_id", tax_id)
        pulled = credit_bureau.pull_report(
            rt, party, application_id=APP, permissible_purpose="credit_transaction", by="u-officer"
        )
        reports.append(pulled.credit_report_id)
    determine(rt, "AR-10", APP, "farmer_rancher_aquatic")
    determine(rt, "AR-11", APP, "full_time")
    determine(rt, "AR-12", APP, "in_territory", record_on_file=True)
    determine(rt, "AR-15", APP, "within_limit")
    return reports


def scored(rt, decision, **details):
    if decision == "approve":
        details.setdefault("approved_terms", {REQUEST: {"payment_amount": "1200.00"}})
    return service.decide(rt, APP, decision, by=APPROVER, risk_rating=5, decision_basis="scored", **details)


def stored(rt, decision_id, attribute):
    found = rt.store.get("credit_decision", decision_id, attribute)
    return None if found is None else found.value


@pytest.mark.spec("173", "023")
def test_a_scored_denial_takes_the_reasons_and_the_reports_of_the_scorecard(drt):
    reports = scored_file(drt, "000-00-0780", "000-00-0640")
    decision_id = scored(drt, "deny")
    assert stored(drt, decision_id, "decision_basis") == "scored"
    assert [item["code"] for item in stored(drt, decision_id, "adverse_reasons")] == [
        "recent_delinquency",
        "high_revolving_use",
        "many_balances",
        "recent_inquiries",
    ]
    assert [item["credit_report_id"] for item in stored(drt, decision_id, "credit_reports_used")] == reports
    for report_id in reports:
        assert drt.store.get("credit_report", report_id, "used_in_decision").value is True
    data = notice_of_action_data(drt, APP, decision_id, recipient_party_id="P2")
    assert "A payment was late in the last twelve months" in render("N-01", data).text


def test_a_scored_approval_follows_an_approve_recommendation(drt):
    reports = scored_file(drt, "000-00-0780", "000-00-0720")
    decision_id = scored(drt, "approve")
    assert status_of(drt, APP) == "approved"
    assert stored(drt, decision_id, "decision_basis") == "scored"
    assert [item["credit_report_id"] for item in stored(drt, decision_id, "credit_reports_used")] == reports


@pytest.mark.parametrize(
    ("tax_ids", "decision", "amount"),
    [
        (("000-00-0780", "000-00-0640"), "approve", "200000.00"),  # the recommendation is decline
        (("000-00-0780", "000-00-0720"), "deny", "200000.00"),  # the recommendation is approve
        (("000-00-0780", "000-00-0700"), "approve", "200000.00"),  # refer
        (("000-00-0780", "000-00-0700"), "deny", "200000.00"),  # refer
        (("000-00-0780", "000-00-0720"), "approve", "300000.00"),  # not scored
        (("000-00-0780", "000-00-0640"), "counteroffer", "200000.00"),
    ],
)
def test_a_scored_decision_that_differs_from_the_recommendation_is_refused(drt, tax_ids, decision, amount):
    scored_file(drt, *tax_ids, amount=amount)
    with pytest.raises(FactError) as refused:
        scored(drt, decision)
    assert refused.value.message
    assert drt.conn.execute("SELECT COUNT(*) FROM credit_decision").fetchone()[0] == 0


@pytest.mark.spec("023")
def test_a_scored_denial_refuses_a_reason_that_the_score_does_not_give(drt):
    scored_file(drt, "000-00-0780", "000-00-0640")
    with pytest.raises(FactError, match="repayment_capacity"):
        scored(drt, "deny", adverse_reasons=["repayment_capacity"])
    decision_id = scored(drt, "deny", adverse_reasons=["many_balances"])
    assert [item["code"] for item in stored(drt, decision_id, "adverse_reasons")] == ["many_balances"]


@pytest.mark.spec("IC-1", "199")
def test_a_scored_approval_over_the_delegated_authority_is_refused(drt):
    scored_file(drt, "000-00-0780", "000-00-0720")
    drt.conn.execute("UPDATE delegation SET max_exposure = '100000.00'")
    with pytest.raises(ControlError) as refused:
        scored(drt, "approve")
    assert "IC-1" in refused.value.spec_ids
    assert drt.conn.execute("SELECT COUNT(*) FROM credit_decision").fetchone()[0] == 0


@pytest.mark.spec("042")
def test_a_decision_with_no_basis_is_judgmental_and_keeps_the_narrative_on_file(drt):
    service.record_narrative(drt, APP, "The cash flow supports the loan.", by=REVIEWER)
    decision_id = deny(drt)
    assert stored(drt, decision_id, "decision_basis") == "judgmental"
    assert stored(drt, decision_id, "credit_narrative") == "The cash flow supports the loan."


@pytest.mark.spec("042")
def test_the_narrative_of_the_call_comes_before_the_narrative_on_file(drt):
    service.record_narrative(drt, APP, "First text.", by=REVIEWER)
    service.record_narrative(drt, APP, "Second text.", by=REVIEWER)
    assert service.narrative(drt, APP) == "Second text."
    decision_id = service.decide(
        drt,
        APP,
        "deny",
        by=APPROVER,
        risk_rating=5,
        adverse_reasons=["credit_history"],
        credit_narrative="Text of the call.",
    )
    assert stored(drt, decision_id, "credit_narrative") == "Text of the call."
    with pytest.raises(WorkflowError):
        service.record_narrative(drt, APP, "Too late.", by=REVIEWER)


@pytest.mark.spec("042")
def test_a_narrative_is_not_a_condition_of_a_decision(drt):
    decision_id = deny(drt)
    assert stored(drt, decision_id, "credit_narrative") is None


def test_an_unknown_basis_and_an_empty_narrative_are_refused(drt):
    with pytest.raises(FactError):
        service.decide(drt, APP, "deny", by=APPROVER, risk_rating=5, decision_basis="automatic")
    with pytest.raises(FactError):
        service.record_narrative(drt, APP, "  ", by=REVIEWER)


@pytest.mark.spec("173", "AR-17")
def test_a_decision_that_names_no_report_leaves_ar17_open(drt):
    report(drt, "R1", "S1", "P1", 640)
    run_rules(drt, APP, by=APPROVER)
    determine(drt, "AR-10", APP, "farmer_rancher_aquatic")
    determine(drt, "AR-11", APP, "full_time")
    determine(drt, "AR-12", APP, "in_territory", record_on_file=True)
    determine(drt, "AR-15", APP, "within_limit")
    decision_id = deny_with(drt, [])
    assert drt.store.get("credit_decision", decision_id, "credit_reports_used") is None
    assert determinations.current(drt.conn, "AR-17", APP).outcome == "indeterminate"
