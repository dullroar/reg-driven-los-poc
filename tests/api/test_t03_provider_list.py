"""The public list act requires dated evidence, not a note alone."""

import pytest

from tests.api.test_deadlines_events import APP, OFFICER, prepare


@pytest.mark.operation("deadlines.record_condition", "deadlines.list")
@pytest.mark.spec("DL-03")
def test_provider_list_note_only_does_not_satisfy_duty(api):
    prepare(api)
    result = api.post(f"{APP}/conditions", {"condition": "settlement_provider_list_sent", "note": "Sent"}, OFFICER)
    assert result.status_code in (400, 422)
    legal = api.get(f"{APP}/deadlines", OFFICER).json()["legal"]
    assert next(row for row in legal if row["deadline_rule_id"] == "DL-03")["status"] == "open"


@pytest.mark.operation("deadlines.record_condition", "deadlines.list")
@pytest.mark.spec("DL-03", "AT-71")
@pytest.mark.parametrize(("closing_day", "status"), [(8, "missed"), (9, "met")])
def test_provider_list_delivery_before_receipt_and_short_closing_interval(api, closing_day, status):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from los.operations import open_session
    from los.workflow.events import record_event

    prepare(api)
    deadlines = api.get(f"{APP}/deadlines", OFFICER).json()
    provider_duty = next(row for row in deadlines["legal"] if row["deadline_rule_id"] == "DL-03")
    assert provider_duty["due_at"] == "2027-03-04"
    assert all(row["deadline_rule_id"] != "DL-03" for row in deadlines["conditions"])
    proof = {
        "credit_request_id": "s01-cr-1",
        "providers": [{"service": "Title search", "name": "Example Settlement Services", "contact": "555-0100"}],
        "consumer_may_choose_other": True,
        "act": "mailed",
        "delivered_on": "2027-03-01",
    }
    response = api.post(
        f"{APP}/conditions", {"condition": "settlement_provider_list_sent", "provider_list": proof}, OFFICER
    )
    assert response.status_code == 200, response.text
    legal = api.get(f"{APP}/deadlines", OFFICER).json()["legal"]
    assert next(row for row in legal if row["deadline_rule_id"] == "DL-03")["status"] == "met"
    with open_session(api.db) as rt:
        record_event(
            rt,
            "s01-app-1",
            "EV-16",
            by=OFFICER,
            occurred_at=datetime(2027, 3, closing_day, 12, tzinfo=ZoneInfo("America/Chicago")),
        )
    legal = api.get(f"{APP}/deadlines", OFFICER).json()["legal"]
    assert next(row for row in legal if row["deadline_rule_id"] == "DL-03")["status"] == status


@pytest.mark.operation("deadlines.record_condition")
@pytest.mark.spec("DL-03")
def test_provider_list_requires_service_contact_and_choice_statement(api):
    prepare(api)
    proof = {"providers": ["Example Settlement Services"], "act": "delivered", "delivered_on": "2027-03-01"}
    assert api.post(
        f"{APP}/conditions", {"condition": "settlement_provider_list_sent", "provider_list": proof}, OFFICER
    ).status_code in (400, 422)


@pytest.mark.operation("fees.charge", "events.list")
@pytest.mark.spec("057", "077")
def test_tolerance_class_api_uses_typed_facts_and_examiner_reads_list(api):
    from los.operations import open_session

    prepare(api)
    proof = {
        "credit_request_id": "s01-cr-1",
        "providers": [{"service": "Title search", "name": "Example", "contact": "555-0100"}],
        "consumer_may_choose_other": True,
        "act": "delivered",
        "delivered_on": "2027-03-01",
    }
    assert (
        api.post(
            f"{APP}/conditions", {"condition": "settlement_provider_list_sent", "provider_list": proof}, OFFICER
        ).status_code
        == 200
    )
    facts = {
        "kind": "service",
        "required": True,
        "may_shop": True,
        "payee": "third_party",
        "service": "Title search",
        "provider_name": "Other",
        "selected_by_consumer": True,
        "bona_fide": True,
        "best_information": True,
        "estimate_basis": "Fictional quote",
    }
    body = {"credit_request_id": "s01-cr-1", "fee_type": "credit_report", "amount": "45.00", "fee_evidence": facts}
    result = api.post(f"{APP}/fees", body, OFFICER)
    assert result.status_code == 200, result.text
    with open_session(api.db) as rt:
        assert rt.store.get("fee", result.json()["fee_id"], "tolerance_bucket").value == "no_limit"
    assert (
        api.post(
            f"{APP}/fees", {**body, "fee_evidence": {**facts, "tolerance_bucket": "no_limit"}}, OFFICER
        ).status_code
        == 422
    )
    events = api.get(f"{APP}/events", "u-exam")
    assert events.status_code == 200
    assert any(
        e["event_type"] == "settlement_provider_list_sent" and e["payload"]["credit_request_id"] == "s01-cr-1"
        for e in events.json()["items"]
    )
