"""N-01 notice of action: content items, ranked reasons (N-R1), the AR-17 content and the receipt event (EV-11)."""

import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.errors import ControlError, FactError
from los.notices import content
from los.notices.render import notice_of_action_data, render
from los.notices.send import record_receipt, send_notice
from los.services import intake
from los.workflow.events import events_of
from los.workflow.states import transition

APP = "APP1"
DECISION = "DEC1"
ADDRESS = "100 Example Road, Sampletown, ST 00000"


def put(rt, entity, entity_id, attribute, value):
    rt.store.set(entity, entity_id, attribute, value, source="seed", collected_by="u1", change_reason="test change")


@pytest.fixture
def app_rt(rt):
    now = rt.clock.now().isoformat()
    rt.conn.execute(
        "INSERT INTO parameter (parameter, scope, value, type, unit, effective_from, mark, source, decision,"
        " approved_by, approved_at) VALUES ('institution_address', 'institution', ?, 'Text', '', '2026-01-01', 'P',"
        " 'test', '', 'u2', ?)",
        (ADDRESS, now),
    )
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, now))
    rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P1', ?, 'u1')", (now,))
    rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP1', ?, 'P1', ?, 'u1')",
        (APP, now),
    )
    rt.conn.execute(
        "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')",
        (DECISION, APP, now),
    )
    put(rt, "credit_decision", DECISION, "decision", "deny")
    put(
        rt,
        "credit_decision",
        DECISION,
        "adverse_reasons",
        [{"rank": 2, "code": "credit_history"}, {"rank": 1, "code": "repayment_capacity"}],
    )
    set_ar17(rt, "not_required", {})
    return rt


def set_ar17(rt, outcome, details):
    rt.conn.execute("UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-17'", (rt.clock.now().isoformat(),))
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-17', '1', 'application', ?, ?, ?, ?)",
        (APP, outcome, json.dumps(details), rt.clock.now().isoformat()),
    )


def add_report(rt):
    now = rt.clock.now().isoformat()
    rt.conn.execute(
        "INSERT INTO credit_report (id, party_id, created_at, created_by) VALUES ('R1', 'P1', ?, 'u1')", (now,)
    )
    rt.conn.execute(
        "INSERT INTO credit_score (id, credit_report_id, created_at, created_by) VALUES ('S1', 'R1', ?, 'u1')", (now,)
    )
    put(rt, "credit_report", "R1", "cra_name", "Sample Credit Bureau")
    put(rt, "credit_report", "R1", "cra_address", "1 Bureau Way, Sampletown")
    put(rt, "credit_report", "R1", "cra_phone", "800-555-0100")
    put(rt, "credit_score", "S1", "score", 640)
    put(rt, "credit_score", "S1", "model_name", "Sample Model")
    put(rt, "credit_score", "S1", "range_low", 300)
    put(rt, "credit_score", "S1", "range_high", 850)
    put(rt, "credit_score", "S1", "score_date", date(2027, 2, 15))
    put(rt, "credit_score", "S1", "key_factors", ["High balances", "Short credit history"])
    set_ar17(rt, "content_required", {"credit_report_ids": ["R1"], "score_disclosure_ids": ["S1"]})


def text_of(rt):
    return render("N-01", notice_of_action_data(rt, APP, DECISION)).text


@pytest.mark.spec("N-01")
def test_n01_has_every_required_content_item(app_rt):
    text = text_of(app_rt)
    assert "Your application for credit was denied." in text  # statement of action
    assert "Demonstration Farm Credit, ACA" in text and ADDRESS in text  # creditor name and address
    assert "Equal Credit Opportunity Act" in text  # the anti-discrimination notice
    assert "Farm Credit Administration" in text  # the agency that administers it
    assert "Repayment capacity" in text  # a principal reason
    assert "may ask for a review" in text
    assert "in writing" in text and "within 30 days after you receive this notice" in text
    assert "independent evaluation of the collateral" in text
    assert "Whom to contact" in text
    assert "appear in person before the credit review committee" in text
    assert "consumer report" not in text.lower()  # no report used: no AR-17 content


@pytest.mark.spec("N-R1")
def test_n01_reasons_print_in_rank_order(app_rt):
    text = text_of(app_rt)
    assert text.index("1. Repayment capacity") < text.index("2. Credit history")


@pytest.mark.spec("N-R1")
def test_n01_reasons_are_codes_only_and_free_text_is_not_read(app_rt):
    put(
        app_rt,
        "credit_decision",
        DECISION,
        "adverse_reasons",
        [{"rank": 1, "code": "credit_history", "text": "The applicant is rude"}],
    )
    assert "rude" not in text_of(app_rt)
    put(app_rt, "credit_decision", DECISION, "adverse_reasons", [{"rank": 1, "code": "failed to score"}])
    with pytest.raises(FactError):
        notice_of_action_data(app_rt, APP, DECISION)


@pytest.mark.spec("N-R1")
def test_n01_an_adverse_decision_with_no_reason_is_refused(app_rt):
    put(app_rt, "credit_decision", DECISION, "adverse_reasons", [])
    with pytest.raises(FactError):
        notice_of_action_data(app_rt, APP, DECISION)


@pytest.mark.spec("N-R1")
def test_n01_decision_of_another_application_is_refused(app_rt):
    with pytest.raises(FactError):
        notice_of_action_data(app_rt, "APP2", DECISION)


@pytest.mark.spec("N-01")
def test_n01_with_a_consumer_report_has_the_ar17_content(app_rt):
    add_report(app_rt)
    text = text_of(app_rt)
    assert "Sample Credit Bureau (fictional), 1 Bureau Way, Sampletown, telephone 800-555-0100" in text  # agency
    assert "The agency did not make this decision" in text
    assert "free copy of your report" in text and "within 60 days" in text
    assert "right to dispute" in text
    assert "Credit score: 640" in text
    assert "Score range: 300 to 850" in text
    assert "Date of the score: 2027-02-15" in text
    assert "Source of the score: Sample Credit Bureau" in text
    assert "- High balances" in text and "- Short credit history" in text


@pytest.mark.spec("N-01")
def test_n01_marks_the_credit_bureau_as_fictional_one_time(app_rt):
    """Finding SYS-D11 (decision D-3, P-14). The stored name does not change."""
    add_report(app_rt)
    assert "Source of the score: Sample Credit Bureau (fictional)" in text_of(app_rt)
    assert app_rt.store.get("credit_report", "R1", "cra_name").value == "Sample Credit Bureau"
    put(app_rt, "credit_report", "R1", "cra_name", "Sample Credit Bureau (fictional)")
    text = text_of(app_rt)
    assert "Sample Credit Bureau (fictional)" in text and "(fictional) (fictional)" not in text


def add_second_score(rt):
    """A second report R2 with the score 701. AR-17 lists both reports."""
    now = rt.clock.now().isoformat()
    rt.conn.execute(
        "INSERT INTO credit_report (id, party_id, created_at, created_by) VALUES ('R2', 'P1', ?, 'u1')", (now,)
    )
    rt.conn.execute(
        "INSERT INTO credit_score (id, credit_report_id, created_at, created_by) VALUES ('S2', 'R2', ?, 'u1')", (now,)
    )
    for name, value in (("cra_name", "Other Bureau"), ("cra_address", "2 Bureau Way"), ("cra_phone", "800-555-0101")):
        put(rt, "credit_report", "R2", name, value)
    for name, value in (
        ("score", 701),
        ("model_name", "Other Model"),
        ("range_low", 300),
        ("range_high", 850),
        ("score_date", date(2027, 2, 16)),
        ("key_factors", ["Recent inquiries"]),
    ):
        put(rt, "credit_score", "S2", name, value)
    set_ar17(rt, "content_required", {"credit_report_ids": ["R1", "R2"], "score_disclosure_ids": ["S1", "S2"]})


@pytest.mark.spec("N-01", "173")
def test_n01_prints_the_ar17_union_of_used_reports(app_rt):
    add_report(app_rt)
    add_second_score(app_rt)
    put(
        app_rt,
        "credit_decision",
        DECISION,
        "credit_reports_used",
        [{"credit_report_id": "R2", "credit_score_ids": ["S2"]}],
    )
    text = text_of(app_rt)
    assert "Credit score: 701" in text and "Other Bureau" in text
    assert "Credit score: 640" in text and "Sample Credit Bureau" in text


@pytest.mark.spec("N-01", "173")
def test_n01_scopes_union_of_reports_and_scores_to_each_recipient(app_rt):
    add_report(app_rt)
    add_second_score(app_rt)
    now = app_rt.clock.now().isoformat()
    app_rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P2', ?, 'u1')", (now,))
    app_rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP2', ?, 'P2', ?, 'u1')",
        (APP, now),
    )
    put(app_rt, "application_party", "AP1", "liability", "primary")
    put(app_rt, "application_party", "AP2", "liability", "primary")
    app_rt.conn.execute("UPDATE credit_report SET party_id = 'P2' WHERE id = 'R2'")
    put(
        app_rt,
        "credit_decision",
        DECISION,
        "credit_reports_used",
        [{"credit_report_id": "R1", "credit_score_ids": ["S1"]}],
    )
    first = render("N-01", notice_of_action_data(app_rt, APP, DECISION, recipient_party_id="P1")).text
    second = render("N-01", notice_of_action_data(app_rt, APP, DECISION, recipient_party_id="P2")).text
    assert "640" in first and "Sample Credit Bureau" in first and "701" not in first and "Other Bureau" not in first
    assert "701" in second and "Other Bureau" in second and "640" not in second and "Sample Credit Bureau" not in second
    with pytest.raises(FactError, match="recipient"):
        notice_of_action_data(app_rt, APP, DECISION, recipient_party_id="P3")


def test_n01_approval_does_not_require_or_print_fcra_content(app_rt):
    put(app_rt, "credit_decision", DECISION, "decision", "approve")
    set_ar17(app_rt, "indeterminate", {})
    assert notice_of_action_data(app_rt, APP, DECISION)["consumer_report"] is None


def test_n01_refuses_unknown_score_use_and_nonrecipient_report_owner(app_rt):
    add_report(app_rt)
    set_ar17(app_rt, "content_required", {"credit_report_ids": ["R1"], "score_use_unknown_report_ids": ["R1"]})
    with pytest.raises(ControlError, match="score use"):
        notice_of_action_data(app_rt, APP, DECISION)
    now = app_rt.clock.now().isoformat()
    app_rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P2', ?, 'u1')", (now,))
    app_rt.conn.execute("UPDATE credit_report SET party_id = 'P2' WHERE id = 'R1'")
    set_ar17(app_rt, "content_required", {"credit_report_ids": ["R1"], "score_disclosure_ids": ["S1"]})
    with pytest.raises(ControlError, match="owner"):
        notice_of_action_data(app_rt, APP, DECISION)


@pytest.mark.spec("N-01")
def test_n01_waits_when_ar17_reads_the_reports_of_another_decision(app_rt):
    add_report(app_rt)
    set_ar17(
        app_rt,
        "content_required",
        {"credit_report_ids": ["R1"], "score_disclosure_ids": ["S1"], "decision_ids": ["DEC-LATER"]},
    )
    with pytest.raises(ControlError, match="another decision"):
        notice_of_action_data(app_rt, APP, DECISION)


@pytest.mark.spec("N-01")
def test_n01_waits_for_a_missing_ar17_determination(app_rt):
    app_rt.conn.execute("UPDATE determination SET superseded_at = ?", (app_rt.clock.now().isoformat(),))
    with pytest.raises(ControlError):
        notice_of_action_data(app_rt, APP, DECISION)


@pytest.mark.spec("N-01")
def test_n01_needs_the_creditor_address(app_rt):
    app_rt.conn.execute("DELETE FROM parameter WHERE parameter = 'institution_address'")
    with pytest.raises(ControlError, match="institution_address"):
        notice_of_action_data(app_rt, APP, DECISION)


@pytest.mark.spec("N-02")
def test_n02_data_comes_from_the_latest_incomplete_mark(app_rt):
    transition(app_rt, APP, "received", by="u1")
    intake.mark_incomplete(app_rt, APP, ["Old item"], by="u1")
    intake.items_supplied(app_rt, APP, by="u1")
    intake.mark_incomplete(app_rt, APP, ["Tax return", "Balance sheet"], by="u1")
    data = content.n02_data(app_rt, APP)
    assert data["items_needed"] == ["Tax return", "Balance sheet"]
    assert data["respond_by"] == date(2027, 3, 31)


@pytest.mark.spec("N-02")
def test_n02_data_is_refused_when_the_application_is_not_incomplete(app_rt):
    with pytest.raises(ControlError, match="not incomplete"):
        content.n02_data(app_rt, APP)


@pytest.mark.spec("N-01")
def test_n01_send_records_ev11_and_receipt_records_ev11_with_received_at(app_rt):
    data = notice_of_action_data(app_rt, APP, DECISION)
    (communication_id,) = send_notice(
        app_rt, APP, "N-01", recipient_party_ids=["P1"], method="us_mail", by="u1", data=data
    )
    (sent,) = events_of(app_rt, APP, "EV-11")
    assert "received_at" not in sent.payload
    received = datetime(2027, 3, 4, 12, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))
    record_receipt(app_rt, communication_id, received, "actual", by="u1")
    receipts = [e for e in events_of(app_rt, APP, "EV-11") if "received_at" in e.payload]
    assert [e.payload["received_at"] for e in receipts] == [received.isoformat()]
    assert receipts[0].occurred_at == received
    (named,) = events_of(app_rt, APP, "notice_received:N-01")
    assert named.payload["received_at"] == received.isoformat()


def test_n02_low_level_send_refuses_oral_delivery(app_rt):
    transition(app_rt, APP, "received", by="u1")
    intake.mark_incomplete(app_rt, APP, ["Tax return"], by="u1")
    data = content.n02_data(app_rt, APP)
    with pytest.raises(ControlError, match="written"):
        send_notice(app_rt, APP, "N-02", recipient_party_ids=["P1"], method="oral", by="u1", data=data)
    assert not events_of(app_rt, APP, "notice_sent:N-02")


def test_counteroffer_with_no_reasons_is_not_combined_adverse_action_proof(app_rt):
    from los.deadlines.notice_clocks import combined_counteroffer_notice
    from los.workflow.events import record_event

    put(app_rt, "credit_decision", DECISION, "decision", "counteroffer")
    record_event(app_rt, APP, "EV-10", by="u1", payload={"decision_id": DECISION, "decision": "counteroffer"})
    data = notice_of_action_data(app_rt, APP, DECISION)
    data["reasons"] = []
    ids = send_notice(
        app_rt,
        APP,
        "N-01",
        recipient_party_ids=["P1"],
        method="us_mail",
        by="u1",
        data=data,
        event_details={"decision_id": DECISION, "decision": "counteroffer"},
    )
    trigger = record_event(
        app_rt, APP, "counteroffer_notified", by="u1", payload={"decision_id": DECISION, "communication_ids": ids}
    )
    assert combined_counteroffer_notice(app_rt, APP, trigger) is None


def test_deficient_incompleteness_notice_does_not_satisfy_receipt_clock(app_rt):
    from los.deadlines.engine import deadlines_of
    from los.workflow.events import record_event

    record_event(app_rt, APP, "EV-01", by="u1")
    transition(app_rt, APP, "received", by="u1")
    intake.mark_incomplete(app_rt, APP, ["Tax return"], by="u1")
    data = content.n02_data(app_rt, APP)
    data["items_needed"] = []
    send_notice(app_rt, APP, "N-02", recipient_party_ids=["P1"], method="us_mail", by="u1", data=data)
    (row,) = [r for r in deadlines_of(app_rt, APP) if r.deadline_rule_id == "DL-09" and r.cls == "M"]
    assert row.status == "open"
    assert not [r for r in deadlines_of(app_rt, APP) if r.deadline_rule_id == "DL-09a" and r.cls == "M"]


def test_incompleteness_window_uses_the_sent_notice_date_and_period(app_rt):
    from dataclasses import replace
    from datetime import timedelta

    from los.deadlines.notice_clocks import incompleteness_cure_due
    from los.services.disclosures import send_incompleteness_notice

    transition(app_rt, APP, "received", by="u1")
    intake.mark_incomplete(app_rt, APP, ["Tax return"], by="u1")
    send_incompleteness_notice(app_rt, APP, by="u1", method="us_mail")
    (event,) = events_of(app_rt, APP, "notice_sent:N-02")
    app_rt.conn.execute("UPDATE parameter SET value = '10' WHERE parameter = 'incomplete_cure_days'")
    later = replace(event, occurred_at=event.occurred_at + timedelta(days=1))
    assert incompleteness_cure_due(app_rt, APP, None, later).due_at == date(2027, 3, 31)


def test_unbound_oral_incompleteness_event_does_not_satisfy_or_start_window(app_rt):
    from los.deadlines.engine import deadlines_of
    from los.workflow.events import record_event

    record_event(app_rt, APP, "EV-01", by="u1")
    record_event(app_rt, APP, "notice_of_incompleteness_sent", by="u1", payload={"method": "oral"})
    rows = deadlines_of(app_rt, APP)
    assert next(r for r in rows if r.deadline_rule_id == "DL-09" and r.cls == "M").status == "open"
    assert not [r for r in rows if r.deadline_rule_id == "DL-09a" and r.cls == "M"]


def test_prior_incompleteness_notice_cannot_satisfy_a_new_cycle(app_rt):
    from dataclasses import replace
    from datetime import timedelta

    from los.deadlines.notice_clocks import incomplete_notice_proved
    from los.services.disclosures import send_incompleteness_notice

    transition(app_rt, APP, "received", by="u1")
    intake.mark_incomplete(app_rt, APP, ["Tax return"], by="u1")
    send_incompleteness_notice(app_rt, APP, by="u1", method="us_mail")
    old = events_of(app_rt, APP, "notice_sent:N-02")[-1]
    intake.items_supplied(app_rt, APP, by="u1")
    intake.mark_incomplete(app_rt, APP, ["Tax return"], by="u1")
    later = replace(old, event_id=old.event_id + 1000, occurred_at=old.occurred_at + timedelta(seconds=1))
    assert incomplete_notice_proved(app_rt, APP, later) == (False, None)


def test_combined_counteroffer_content_requires_matching_record_and_immutable_message(app_rt):
    from los.deadlines.notice_clocks import combined_counteroffer_notice
    from los.review.ecoa import _combined_contents
    from los.workflow.events import record_event

    put(app_rt, "credit_decision", DECISION, "decision", "counteroffer")
    record_event(app_rt, APP, "EV-10", by="u1", payload={"decision_id": DECISION, "decision": "counteroffer"})
    data = notice_of_action_data(app_rt, APP, DECISION)
    ids = send_notice(
        app_rt,
        APP,
        "N-01",
        recipient_party_ids=["P1"],
        method="us_mail",
        by="u1",
        data=data,
        event_details={"decision_id": DECISION, "decision": "counteroffer"},
    )
    trigger = record_event(
        app_rt, APP, "counteroffer_notified", by="u1", payload={"decision_id": DECISION, "communication_ids": ids}
    )
    combined = combined_counteroffer_notice(app_rt, APP, trigger)
    assert combined is not None
    assert _combined_contents(app_rt, APP, DECISION, trigger, combined) is not None
    from dataclasses import replace

    wrong = replace(trigger, payload={**trigger.payload, "communication_ids": ["unrelated"]})
    assert _combined_contents(app_rt, APP, DECISION, wrong, combined) is None
    put(app_rt, "credit_decision", DECISION, "adverse_reasons", ["collateral_value"])
    assert _combined_contents(app_rt, APP, DECISION, trigger, combined) is None
    put(
        app_rt,
        "credit_decision",
        DECISION,
        "adverse_reasons",
        [
            {"rank": 2, "code": "credit_history"},
            {"rank": 1, "code": "repayment_capacity"},
        ],
    )
    assert _combined_contents(app_rt, APP, DECISION, trigger, combined) is None
    import sqlite3

    with pytest.raises(sqlite3.IntegrityError):
        app_rt.conn.execute(
            "UPDATE communication SET content = content || ' changed' WHERE communication_id = ?", (ids[0],)
        )
