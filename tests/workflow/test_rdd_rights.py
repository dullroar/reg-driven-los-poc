"""The closing hold is separate from rate-review policy and proof."""

from datetime import date, datetime

import pytest

from los.clock import FixedClock
from los.deadlines.conditions import condition_state
from los.deadlines.rdd_rights import assess
from los.operations.registry import call_operation
from los.workflow.events import record_event
from los.workflow.gates import check
from tests.deadlines.test_rdd_rights import APP, REQUEST, ZONE, rate_case  # noqa: F401
from tests.notices.test_n04_n11 import key, put


def send(rt):
    result = call_operation(
        rt,
        "u-officer",
        "notices.send",
        path={"application_id": APP, "notice_id": "N-05"},
        body={"recipient_party_id": "P1", "method": "us_mail"},
    )
    assert result.ok, result.data


def test_unknown_legal_scope_blocks_despite_notice_and_approved_credit_exception(rate_case):  # noqa: F811
    rt = rate_case()
    send(rt)
    assert condition_state(rt, APP, "DL-25") == "open"
    assert any(item.code == "DL-25_NOT_MET" for item in check(rt, "G-05", APP).blockers)
    key(rt, "credit_decision", "D1", application_id=APP)
    put(rt, "credit_decision", "D1", "exceptions", [{"standard": "rate_review", "approved_by": "u-appr"}])
    assert any(item.code == "DL-25_NOT_MET" for item in check(rt, "G-05", APP).blockers)


@pytest.mark.parametrize(("send_before", "expected"), [(True, "met"), (False, "policy_exception")])
def test_same_day_send_uses_request_closing_instant(rate_case, send_before, expected):  # noqa: F811
    rt = rate_case()
    if send_before:
        send(rt)
    rt.clock = FixedClock(datetime(2027, 3, 3, 12, tzinfo=ZONE))
    rt.store.clock = rt.clock
    if not send_before:
        send(rt)
    closing = datetime(2027, 3, 3, 11, tzinfo=ZONE)
    key(rt, "loan", "L1", credit_request_id=REQUEST)
    rt.store.set("loan", "L1", "consummated_at", closing, source="system_derived", collected_by="u1")
    record_event(rt, APP, "EV-16", by="u1", occurred_at=closing)
    assert assess(rt, APP, due=closing.date())["courtesy_status"] == expected
    key(rt, "credit_request", "CR2", application_id=APP)
    assert assess(rt, APP, due=closing.date())["legal_scope"] == "unknown"
    assert assess(rt, APP, due=closing.date())["courtesy_status"] == "review"


def test_backdated_send_recorded_after_closing_is_review(rate_case):  # noqa: F811
    from los.services.disclosures import send_rate_review_notice

    rt = rate_case()
    rt.clock = FixedClock(datetime(2027, 3, 3, 12, tzinfo=ZONE))
    rt.store.clock = rt.clock
    closing = datetime(2027, 3, 3, 11, tzinfo=ZONE)
    key(rt, "loan", "L1", credit_request_id=REQUEST)
    rt.store.set("loan", "L1", "consummated_at", closing, source="system_derived", collected_by="u1")
    record_event(rt, APP, "EV-16", by="u1", occurred_at=closing)
    send_rate_review_notice(rt, APP, by="u-officer", method="us_mail", sent_at=datetime(2027, 3, 3, 10, tzinfo=ZONE))
    assert assess(rt, APP, due=closing.date())["courtesy_status"] == "review"


def test_late_tila_courtesy_is_policy_only_on_supported_source_date(rate_case):  # noqa: F811
    rt = rate_case(date(2026, 12, 7), "personal_family_household")
    rt.clock = FixedClock(datetime(2026, 12, 7, 12, tzinfo=ZONE))
    rt.store.clock = rt.clock
    send(rt)
    closing = datetime(2026, 12, 7, 11, tzinfo=ZONE)
    key(rt, "loan", "L1", credit_request_id=REQUEST)
    rt.store.set("loan", "L1", "consummated_at", closing, source="system_derived", collected_by="u1")
    record_event(rt, APP, "EV-16", by="u1", occurred_at=closing)
    result = assess(rt, APP, due=closing.date())
    assert result["legal_status"] == "not_applicable"
    assert result["courtesy_status"] == "policy_exception"
