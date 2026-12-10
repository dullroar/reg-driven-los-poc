"""Scoped flood duties preserve dated and historical evidence."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.conditions import condition_state
from los.deadlines.engine import deadlines_of, sync
from los.services.disclosures import record_flood_notice_receipt, send_flood_notice
from los.workflow.events import record_event
from tests.deadlines.test_a14_flood_sibling_recur import APP, REQUEST

pytest_plugins = ("tests.deadlines.test_a14_flood_sibling_recur",)


@pytest.mark.spec("DL-27")
def test_recur_flood_notice_late_receipt_keeps_original_deadline_and_evidence(flood):
    rt = flood
    record_event(rt, APP, "determinations_changed", by="u-officer", payload={"expected_closing_date": "2027-04-01"})
    (before,) = [row for row in deadlines_of(rt, APP) if row.deadline_rule_id == "DL-27" and row.status == "open"]
    assert before.due_at == date(2027, 3, 22)
    send_flood_notice(rt, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    rt.clock.set(datetime(2027, 3, 23, 12, tzinfo=ZoneInfo(INSTITUTION_ZONE)))
    record_flood_notice_receipt(rt, APP, rt.clock.now(), by="u-officer")
    (after,) = [row for row in deadlines_of(rt, APP) if row.deadline_id == before.deadline_id]
    assert after.status == "missed" and after.due_at == before.due_at and after.satisfied_by_event_id is not None
    assert condition_state(rt, APP, "DL-27") == "open"
    for _ in range(10):
        sync(rt, APP)
    assert next(row for row in deadlines_of(rt, APP) if row.deadline_id == before.deadline_id) == after


@pytest.mark.spec("DL-27")
def test_recur_flood_notice_reopens_after_confirmed_non_sfha_then_sfha(flood):
    from los.rules.engine import run_rules
    from los.services.facts import record_facts

    rt = flood
    send_flood_notice(rt, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    record_flood_notice_receipt(rt, APP, rt.clock.now(), by="u-officer")
    (original,) = [row for row in deadlines_of(rt, APP) if row.deadline_rule_id == "DL-27" and row.status == "met"]
    record_facts(
        rt,
        "flood_determination",
        "s06-fd-1",
        {"in_sfha": "N"},
        by="u-officer",
        source="document",
        change_reason="Map correction",
    )
    run_rules(rt, APP, by="u-officer")
    assert condition_state(rt, APP, "DL-27") == "not_applicable"
    record_facts(
        rt,
        "flood_determination",
        "s06-fd-1",
        {"in_sfha": "Y"},
        by="u-officer",
        source="document",
        change_reason="New map",
    )
    run_rules(rt, APP, by="u-officer")
    rows = [row for row in deadlines_of(rt, APP) if row.deadline_rule_id == "DL-27"]
    assert next(row for row in rows if row.deadline_id == original.deadline_id) == original
    new = [row for row in rows if row.deadline_id != original.deadline_id and row.status == "open"]
    assert len(new) == 1 and new[0].satisfied_by_event_id is None
    assert condition_state(rt, APP, "DL-27") == "open"


@pytest.mark.spec("DL-28")
def test_recur_changed_coverage_preserves_old_proof_and_opens_new_duty(flood):
    from decimal import Decimal

    from los.deadlines.flood_sibling_evidence import ready_insurance_duties, record_insurance
    from los.services.facts import create_row, record_facts
    from tests.deadlines.test_a14_flood_sibling_recur import COL

    rt = flood
    policy = create_row(rt, "insurance_policy", by="u-officer", parents={"collateral_id": COL})
    record_facts(
        rt,
        "insurance_policy",
        policy,
        {
            "building_coverage": Decimal("250000.00"),
            "effective_date": date(2027, 1, 1),
            "expiry_date": date(2028, 1, 1),
        },
        by="u-officer",
        source="document",
    )
    sync(rt, APP)
    (item,) = ready_insurance_duties(rt, APP)
    record_insurance(rt, APP, item["deadline_id"], by="u-officer", note="Verified coverage")
    original = next(row for row in deadlines_of(rt, APP) if row.deadline_id == item["deadline_id"])
    assert original.status == "met"
    record_facts(
        rt,
        "insurance_policy",
        policy,
        {"building_coverage": Decimal("260000.00")},
        by="u-officer",
        source="document",
        change_reason="Coverage endorsement",
    )
    sync(rt, APP)
    rows = [row for row in deadlines_of(rt, APP) if row.deadline_rule_id == "DL-28"]
    assert next(row for row in rows if row.deadline_id == original.deadline_id) == original
    fresh = [row for row in rows if row.deadline_id != original.deadline_id and row.status == "open"]
    assert len(fresh) == 1 and fresh[0].satisfied_by_event_id is None
    assert condition_state(rt, APP, "DL-28") == "open"
