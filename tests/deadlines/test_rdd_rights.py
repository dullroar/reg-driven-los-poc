"""Dated rate-review notice policy and its retained evidence."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from los.clock import FixedClock
from los.deadlines.conditions import condition_state
from los.deadlines.rdd_rights import _law_on, _scope_outcome, assess, policy, written_send
from los.errors import ControlError
from los.operations.registry import call_operation
from los.rules.engine import run_rules
from los.workflow.events import events_of, record_event
from tests.notices.test_n04_n11 import key, put

ZONE = ZoneInfo("America/Chicago")
APP, REQUEST = "APP1", "CR1"


@pytest.fixture
def rate_case(rt):
    def make(day=date(2027, 3, 3), purpose="agricultural"):
        rt.clock = FixedClock(datetime(day.year, day.month, day.day, 10, tzinfo=ZONE))
        rt.store.clock = rt.clock
        key(rt, "application", APP)
        key(rt, "party", "P1")
        key(rt, "application_party", "AP1", application_id=APP, party_id="P1")
        key(rt, "credit_request", REQUEST, application_id=APP)
        key(rt, "purpose_allocation", "PA1", credit_request_id=REQUEST)
        put(rt, "application_party", "AP1", "role", "applicant")
        put(rt, "application_party", "AP1", "liability", "primary")
        put(rt, "party", "P1", "party_kind", "individual")
        put(rt, "party", "P1", "legal_name", "Synthetic Borrower")
        put(rt, "purpose_allocation", "PA1", "purpose_class", purpose)
        put(rt, "purpose_allocation", "PA1", "amount", Decimal("100000"))
        rt.conn.execute(
            "INSERT OR IGNORE INTO app_user (user_id,display_name,roles) VALUES (?, ?, ?)",
            ("u-officer", "Officer", '["loan_officer"]'),
        )
        run_rules(rt, APP, only=("AR-01", REQUEST))
        run_rules(rt, APP, only=("AR-03", REQUEST))
        record_event(rt, APP, "EV-01", by="setup")
        return rt

    return make


def test_real_business_scope_and_stale_purpose(rate_case):
    rt = rate_case(date(2026, 12, 7), "business_commercial")
    assert _law_on(rt, date(2026, 12, 7))
    assert _scope_outcome(rt, REQUEST, rt.clock.today()) == "non_tila"
    assert assess(rt, APP, due=rt.clock.today())["legal_scope"] == "applicable"
    put(rt, "purpose_allocation", "PA1", "amount", Decimal("110000"))
    assert _scope_outcome(rt, REQUEST, rt.clock.today()) == "unknown"
    assert assess(rt, APP)["legal_scope"] == "unknown"
    run_rules(rt, APP, only=("AR-01", REQUEST))
    assert _scope_outcome(rt, REQUEST, rt.clock.today()) == "non_tila"
    run_rules(rt, APP, only=("AR-03", REQUEST))
    assert _scope_outcome(rt, REQUEST, rt.clock.today()) == "non_tila"


def test_known_source_date_and_single_formal_recipient_have_proved_notice(rate_case):
    rt = rate_case(date(2026, 12, 7), "business_commercial")
    result = call_operation(
        rt,
        "u-officer",
        "notices.send",
        path={"application_id": APP, "notice_id": "N-05"},
        body={"recipient_party_id": "P1", "method": "us_mail"},
    )
    assert result.ok, result.data
    assessment = assess(rt, APP, due=rt.clock.today())
    assert assessment["legal_scope"] == "applicable"
    assert assessment["legal_status"] == "met"
    assert assessment["courtesy_status"] == "met"


@pytest.mark.parametrize(
    ("day", "legal_scope", "legal_status"),
    [(date(2026, 12, 7), "applicable", "met"), (date(2027, 3, 3), "unknown", "review")],
)
def test_actual_receipt_is_distinct_from_formal_scope_and_courtesy(rate_case, day, legal_scope, legal_status):
    rt = rate_case(day, "business_commercial")
    sent = call_operation(
        rt,
        "u-officer",
        "notices.send",
        path={"application_id": APP, "notice_id": "N-05"},
        body={"recipient_party_id": "P1", "method": "us_mail"},
    )
    assert sent.ok, sent.data
    (communication,) = sent.data["communication_ids"]
    send_event = events_of(rt, APP, "notice_sent:N-05")[-1]
    assert written_send(rt, APP, send_event)
    before = assess(rt, APP, due=day)
    assert (before["legal_scope"], before["legal_status"], before["courtesy_status"]) == (
        legal_scope,
        legal_status,
        "met",
    )
    assert not events_of(rt, APP, "notice_received:N-05")
    receipt = call_operation(
        rt,
        "u-officer",
        "notices.record_receipt",
        path={"communication_id": communication},
        body={"received_on": day.isoformat(), "receipt_note": "Synthetic signed acknowledgment"},
    )
    assert receipt.ok, receipt.data
    (event,) = events_of(rt, APP, "notice_received:N-05")
    assert event.payload["communication_id"] == communication
    assert event.payload["receipt_basis"] == "actual"
    assert event.event_id > send_event.event_id
    after = assess(rt, APP, due=day)
    assert (after["legal_scope"], after["legal_status"], after["courtesy_status"], after["formal_recipient"]) == (
        before["legal_scope"],
        before["legal_status"],
        before["courtesy_status"],
        before["formal_recipient"],
    )


def test_multiple_borrower_courtesy_does_not_prove_formal_designation(rate_case):
    rt = rate_case(date(2026, 12, 7), "business_commercial")
    key(rt, "party", "P2")
    key(rt, "application_party", "AP2", application_id=APP, party_id="P2")
    put(rt, "application_party", "AP2", "role", "co_applicant")
    put(rt, "application_party", "AP2", "liability", "primary")
    put(rt, "party", "P2", "legal_name", "Second Borrower")
    result = call_operation(
        rt,
        "u-officer",
        "notices.send",
        path={"application_id": APP, "notice_id": "N-05"},
        body={"recipient_party_id": "P1", "method": "us_mail"},
    )
    assert result.ok, result.data
    assessment = assess(rt, APP)
    assert assessment["courtesy_status"] == "met"
    assert assessment["legal_scope"] == "applicable"
    assert assessment["legal_status"] == "review"
    assert assessment["formal_recipient"] == "review_required"
    assert "designation" in assessment["formal_recipient_reason"]


def test_current_registered_send_is_scoped_and_bare_event_does_not_complete(rate_case):
    rt = rate_case()
    assert policy(rt, rt.clock.today()) == "active"
    bare = record_event(rt, APP, "notice_sent:N-05", by="u-officer")
    assert not written_send(rt, APP, bare)
    method_only = record_event(rt, APP, "notice_sent:N-05", by="u-officer", payload={"method": "us_mail"})
    assert not written_send(rt, APP, method_only)
    assert condition_state(rt, APP, "DL-25") == "open"
    outcome = call_operation(
        rt,
        "u-officer",
        "notices.send",
        path={"application_id": APP, "notice_id": "N-05"},
        body={"recipient_party_id": "P1", "method": "us_mail"},
    )
    assert outcome.ok, outcome.data
    sent = events_of(rt, APP, "notice_sent:N-05")[-1]
    assert written_send(rt, APP, sent)
    result = assess(rt, APP)
    assert result["courtesy_status"] == "met"
    assert result["legal_scope"] == "unknown"  # The sealed law has no 2027 effective-date row.
    assert condition_state(rt, APP, "DL-25") == "open"
    put(rt, "purpose_allocation", "PA1", "amount", Decimal("120000"))
    run_rules(rt, APP, only=("AR-01", REQUEST))
    assert not written_send(rt, APP, sent)
    repeated = call_operation(
        rt,
        "u-officer",
        "notices.send",
        path={"application_id": APP, "notice_id": "N-05"},
        body={"recipient_party_id": "P1", "method": "us_mail"},
    )
    assert repeated.ok, repeated.data
    sent = events_of(rt, APP, "notice_sent:N-05")[-1]
    assert written_send(rt, APP, sent)
    key(rt, "party", "P2")
    key(rt, "application_party", "AP2", application_id=APP, party_id="P2")
    put(rt, "application_party", "AP2", "role", "co_applicant")
    assert not written_send(rt, APP, sent)
    assert condition_state(rt, APP, "DL-25") == "open"


def test_registered_send_covers_each_borrower(rate_case):
    rt = rate_case()
    key(rt, "party", "P2")
    key(rt, "application_party", "AP2", application_id=APP, party_id="P2")
    put(rt, "application_party", "AP2", "role", "co_applicant")
    put(rt, "party", "P2", "legal_name", "Second Borrower")
    outcome = call_operation(
        rt,
        "u-officer",
        "notices.send",
        path={"application_id": APP, "notice_id": "N-05"},
        body={"recipient_party_id": "P1", "method": "us_mail"},
    )
    assert outcome.ok, outcome.data
    assert len(outcome.data["communication_ids"]) == 2
    event = events_of(rt, APP, "notice_sent:N-05")[-1]
    assert written_send(rt, APP, event)


def test_legacy_marker_does_not_clear_after_new_scope(rate_case):
    rt = rate_case(date(2027, 3, 1))
    record_event(rt, APP, "notice_sent:N-05", by="u-officer")
    assert condition_state(rt, APP, "DL-25") == "met"
    rt.clock = FixedClock(datetime(2027, 3, 3, 10, tzinfo=ZONE))
    rt.store.clock = rt.clock
    key(rt, "credit_request", "CR2", application_id=APP)
    assert condition_state(rt, APP, "DL-25") == "open"
    assert assess(rt, APP)["legal_scope"] == "unknown"


def test_old_bare_marker_does_not_clear_current_courtesy_with_known_scope(rate_case, monkeypatch):
    rt = rate_case(date(2027, 3, 1), "personal_family_household")
    record_event(rt, APP, "notice_sent:N-05", by="u-officer")
    rt.clock = FixedClock(datetime(2027, 3, 3, 10, tzinfo=ZONE))
    rt.store.clock = rt.clock
    monkeypatch.setattr("los.deadlines.rdd_rights._law_on", lambda *args: True)
    assert assess(rt, APP)["legal_scope"] == "not_applicable"
    assert assess(rt, APP)["courtesy_status"] == "review"
    assert condition_state(rt, APP, "DL-25") == "open"


def test_old_application_accepts_proved_current_notice_but_not_new_request(rate_case):
    rt = rate_case(date(2027, 3, 1), "personal_family_household")
    rt.clock = FixedClock(datetime(2027, 3, 3, 10, tzinfo=ZONE))
    rt.store.clock = rt.clock
    result = call_operation(
        rt,
        "u-officer",
        "notices.send",
        path={"application_id": APP, "notice_id": "N-05"},
        body={"recipient_party_id": "P1", "method": "us_mail"},
    )
    assert result.ok, result.data
    assert condition_state(rt, APP, "DL-25") == "met"
    assert assess(rt, APP)["legal_scope"] == "unknown"
    key(rt, "credit_request", "CR2", application_id=APP)
    assert condition_state(rt, APP, "DL-25") == "open"


def test_unmatched_one_rate_setting_does_not_clear_the_hold(rate_case):
    rt = rate_case()
    rt.conn.execute("UPDATE parameter SET value='false' WHERE parameter='offers_differential_rates'")
    assert assess(rt, APP)["courtesy_status"] == "review"
    assert condition_state(rt, APP, "DL-25") == "open"


def test_one_rate_and_missing_rate_switch_in_legacy_replay(rate_case):
    rt = rate_case(date(2026, 12, 7))
    rt.conn.execute("DELETE FROM rdd_binding")
    rt.conn.execute("UPDATE parameter SET value='false' WHERE parameter='offers_differential_rates'")
    assert condition_state(rt, APP, "DL-25") == "not_applicable"
    assert assess(rt, APP)["courtesy_status"] == "not_applicable"
    rt.conn.execute("DELETE FROM parameter WHERE parameter='offers_differential_rates'")
    assert condition_state(rt, APP, "DL-25") == "open"
    assert assess(rt, APP)["courtesy_status"] == "review"


def test_unavailable_sealed_policy_holds_current_duty(rate_case, monkeypatch):
    rt = rate_case()
    monkeypatch.setattr("los.deadlines.rdd_rights._sealed", lambda *args: None)
    assert policy(rt, rt.clock.today()) == "unknown"
    assert condition_state(rt, APP, "DL-25") == "open"


def test_future_notice_cannot_be_recorded_as_current(rate_case):
    from los.services.disclosures import send_rate_review_notice

    rt = rate_case()
    with pytest.raises(ControlError):
        send_rate_review_notice(rt, APP, by="u-officer", method="us_mail", sent_at=rt.clock.now() + timedelta(days=1))
