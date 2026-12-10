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

