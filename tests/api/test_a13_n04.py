"""A13 N-04 explicit request and disclosure evidence (test-first draft)."""

from decimal import Decimal

import pytest

import los.services.valuation  # noqa: F401
from los.operations import open_session
from tests.notices.test_n04_n11 import app_rt, key, put


@pytest.fixture
def closing_group_notice_fixture(api):
    with open_session(api.db) as rt:
        app_rt.__wrapped__(rt)
        key(rt, "credit_request", "CR2", application_id="APP1")
        for attr, value in {
            "product_id": "term_real_estate",
            "credit_form": "closed_end",
            "requested_amount": Decimal("200000.00"),
            "term_months": 240,
            "payment_frequency": "monthly",
        }.items():
            put(rt, "credit_request", "CR2", attr, value)
        for request_id in ("CR1", "CR2"):
            rt.conn.execute(
                "INSERT INTO determination (rule_id,rule_version,subject_entity,subject_id,outcome,details,"
                "evaluated_at) "
                "VALUES ('AR-09','1','credit_request',?,'required','{}',?)",
                (request_id, rt.clock.now().isoformat()),
            )
        rt.conn.commit()
    return api


def test_closing_group_n04_can_send_for_one_named_eligible_request(closing_group_notice_fixture):
    api = closing_group_notice_fixture
    path = "/applications/APP1/notices/N-04/send"
    result = api.post(path, {"recipient_party_id": "P1", "method": "us_mail", "credit_request_id": "CR1"}, "u-officer")
    assert result.status_code == 200, result.text
    communication = api.get("/communications/" + result.json()["communication_ids"][0], "u-officer").json()
    assert communication["data_snapshot"]["credit_request_id"] == "CR1"
    assert "2000.00" in communication["content"] and "1000.00" in communication["content"]
    events = api.get("/applications/APP1/events", "u-officer").json()["items"]
    assert any(e["event_type"] == "notice_sent:N-04" and e["payload"]["credit_request_id"] == "CR1" for e in events)


def test_shared_group_n04_current_each_loan_and_written_scope(closing_group_notice_fixture):
    from datetime import date

    from los.deadlines.conditions import condition_state
    from los.services.closing_groups import record_group

    api = closing_group_notice_fixture
    path = "/applications/APP1/notices/N-04/send"
    body = {"recipient_party_id": "P1", "method": "us_mail", "credit_request_id": "CR1"}
    before = api.post(path, body, "u-officer")
    assert before.status_code == 200, before.text
    with open_session(api.db) as rt:
        put(rt, "application_party", "AP1", "role", "borrower")
        put(rt, "application_party", "AP1", "signs_note", True)
        key(rt, "pricing_terms", "PT2", credit_request_id="CR2")
        put(rt, "pricing_terms", "PT2", "rate_type", "fixed")
        put(rt, "pricing_terms", "PT2", "note_rate", Decimal("7.250"))
        put(rt, "pricing_terms", "PT2", "rate_set_date", date(2027, 2, 20))
        group = record_group(
            rt,
            "APP1",
            borrower_party_id="P1",
            closing_date=date(2027, 4, 1),
            closing_evidence="planned closing",
            members=[
                {"credit_request_id": x, "stock_requirement": "required", "stock_evidence": "stock record"}
                for x in ("CR1", "CR2")
            ],
            costs=[
                {"kind": "stock", "amount": "300.00", "description": "stock", "source_reference": "stock doc"},
                {
                    "kind": "origination",
                    "amount": "600.00",
                    "description": "charge",
                    "source_reference": "fee doc",
                    "paid_by": "applicant",
                    "paid_to_category": "creditor",
                    "one_time_loan_making_charge": True,
                },
            ],
            by="u-officer",
        )
        assert condition_state(rt, "APP1", "DL-24") == "open"
    items = api.get("/applications/APP1/notices", "u-officer").json()["items"]
    assert {item["credit_request_id"] for item in items if item["notice_id"] == "N-04"} == {"CR1", "CR2"}
    oral = api.post(path, {**body, "method": "oral"}, "u-officer")
    assert oral.status_code == 403
    first = api.post(path, body, "u-officer")
    assert first.status_code == 200, first.text
    with open_session(api.db) as rt:
        assert condition_state(rt, "APP1", "DL-24") == "open"
    items = api.get("/applications/APP1/notices", "u-officer").json()["items"]
    assert [item["credit_request_id"] for item in items if item["notice_id"] == "N-04"] == ["CR2"]
    second = api.post(path, {**body, "credit_request_id": "CR2"}, "u-officer")
    assert second.status_code == 200, second.text
    first_comm = api.get("/communications/" + first.json()["communication_ids"][0], "u-officer").json()
    second_comm = api.get("/communications/" + second.json()["communication_ids"][0], "u-officer").json()
    assert first_comm["data_snapshot"]["closing_group_id"] == second_comm["data_snapshot"]["closing_group_id"] == group
    assert "Shared required stock: 200.00" in first_comm["content"]
    assert "Shared required stock: 100.00" in second_comm["content"]
    assert "Shared origination charge: 400.00" in first_comm["content"]
    assert "Shared origination charge: 200.00" in second_comm["content"]
    with open_session(api.db) as rt:
        assert condition_state(rt, "APP1", "DL-24") == "met"
        from los.deadlines.fca_eir_evidence import grouped_notice_status

        assert all(grouped_notice_status(rt, "APP1", no_later_than=date(2027, 3, 1)).values())
        assert not any(grouped_notice_status(rt, "APP1", no_later_than=date(2027, 2, 28)).values())
        put(rt, "credit_request", "CR2", "requested_amount", Decimal("250000.00"))
        assert condition_state(rt, "APP1", "DL-24") == "open"
    assert api.post(path, body, "u-officer").status_code == 403
