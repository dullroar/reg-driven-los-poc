"""A12 completion evidence over HTTP for Reg B and HPML valuations."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.operations import open_session
from los.rules import determinations
from los.rules.base import Result, RuleContext
from los.rules.sources import DatabaseSource
from los.workflow.events import record_event

APP = "s01-app-1"
REQUEST = "s01-cr-1"
APPLICANT = "s01-party-1"
OFFICER = "u-officer"
ZONE = ZoneInfo(INSTITUTION_ZONE)


def day(month, date):
    return datetime(2027, month, date, 9, tzinfo=ZONE)


def source_scope(api, rule_id, *, track_terminal=True):
    def event(rt, kind, month, date, **payload):
        return record_event(rt, APP, kind, by=OFFICER, occurred_at=day(month, date), payload=payload)

    with open_session(api.db) as rt:
        for index, valuation_id in enumerate(("V1", "V2"), start=1):
            rt.conn.execute(
                "INSERT INTO valuation (id, collateral_id, created_at, created_by) VALUES (?, ?, ?, ?)",
                (valuation_id, "s01-col-1", day(3, index).isoformat(), "u-appraiser"),
            )
            rt.store.set(
                "valuation", valuation_id, "valuation_kind", "appraisal", source="document", collected_by="u-appraiser"
            )
            rt.store.set(
                "valuation", valuation_id, "completed_at", day(3, index), source="document", collected_by="u-appraiser"
            )
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
        if rule_id == "DL-14b":
            determinations.store(
                rt.conn, "AR-07", REQUEST, Result("applies", details={"appraisal_copies_required": True}), ctx, rt.clock
            )
            event(
                rt,
                "appraisal_copy_waiver",
                3,
                1,
                applicant_party_id=APPLICANT,
                affirmative=True,
                form="written",
                evidence="Signed note",
            )
        else:
            determinations.store(
                rt.conn, "AR-05", REQUEST, Result("hpml", details={"appraisal_required": True}), ctx, rt.clock
            )
        v1 = event(rt, "EV-08", 3, 1, valuation_id="V1").event_id
        v2 = event(rt, "EV-08", 3, 2, valuation_id="V2").event_id
        if track_terminal:
            event(rt, "will_not_consummate", 3, 3)
    changed = api.post("/clock", {"now": day(4, 10).isoformat()}, "u-admin")
    assert changed.status_code == 200, changed.text
    return v1, v2


def row(api, rule_id):
    response = api.get(f"/applications/{APP}/deadlines", OFFICER)
    assert response.status_code == 200, response.text
    (found,) = [item for item in response.json()["legal"] if item["deadline_rule_id"] == rule_id]
    return found


def copy(api, valuation, version, month, date):
    sent = api.post(
        f"/applications/{APP}/valuation-copies",
        {
            "valuation_id": valuation,
            "version_event_id": version,
            "recipient_party_id": APPLICANT,
            "method": "in_person",
            "delivered_at": day(month, date).isoformat(),
        },
        OFFICER,
    )
    assert sent.status_code == 200, sent.text
    return sent.json()["event_id"]


@pytest.mark.spec("DL-14b", "DL-16")
@pytest.mark.operation("valuations.record_completion")
@pytest.mark.parametrize("rule_id", ["DL-14b", "DL-16 not closed"])
@pytest.mark.parametrize("month,date,status", [(4, 2, "met"), (4, 3, "missed")])
@pytest.mark.spec("AT-38")
def test_valuation_completion_duty_is_scoped_and_retains_lateness(api, rule_id, month, date, status):
    v1, v2 = source_scope(api, rule_id)
    start = row(api, rule_id)
    assert start["due_at"] == "2027-04-02" and start["status"] == "open"
    endpoint = f"/applications/{APP}/deadlines/{start['deadline_id']}/valuation-completion"
    a = copy(api, "V1", v1, 3, 15)
    missing = api.post(endpoint, {"copy_event_ids": [a]}, OFFICER)
    assert missing.status_code == 422, missing.text
    assert row(api, rule_id)["status"] == "open"
    b = copy(api, "V2", v2, month, date)
    posted = api.post(endpoint, {"copy_event_ids": [a, b]}, OFFICER)
    assert posted.status_code == 200, posted.text
    found = row(api, rule_id)
    assert (found["due_at"], found["status"]) == (start["due_at"], status)
    assert found["satisfied_by_event_id"] == posted.json()["event_id"]


@pytest.mark.spec("DL-14b")
@pytest.mark.operation("valuations.record_completion")
def test_reg_b_valuation_completion_needs_the_latest_version(api):
    first, old = source_scope(api, "DL-14b")
    with open_session(api.db) as rt:
        latest = record_event(
            rt, APP, "EV-08", by=OFFICER, occurred_at=day(3, 5), payload={"valuation_id": "V2"}
        ).event_id
    first_sent = copy(api, "V1", first, 3, 12)
    older_sent = copy(api, "V2", old, 3, 13)
    old_copies = [first_sent, older_sent]
    # An old copy cannot cover the newer version of the same appraisal.
    pending = row(api, "DL-14b")
    assert pending["status"] == "open"
    endpoint = f"/applications/{APP}/deadlines/{pending['deadline_id']}/valuation-completion"
    assert api.post(endpoint, {"copy_event_ids": old_copies}, OFFICER).status_code == 422
    current_sent = copy(api, "V2", latest, 4, 2)
    completion = api.post(endpoint, {"copy_event_ids": [first_sent, current_sent]}, OFFICER)
    assert completion.status_code == 200, completion.text
    assert row(api, "DL-14b")["satisfied_by_event_id"] == completion.json()["event_id"]


@pytest.mark.spec("DL-14b")
def test_valuation_completion_is_available_after_actual_withdrawal(api):
    source_scope(api, "DL-14b", track_terminal=False)
    response = api.post(f"/applications/{APP}/withdraw", {}, OFFICER)
    assert response.status_code == 200, response.text
    duty = row(api, "DL-14b")
    assert (duty["trigger_event"], duty["due_at"], duty["status"]) == ("will_not_consummate", "2027-05-10", "open")
