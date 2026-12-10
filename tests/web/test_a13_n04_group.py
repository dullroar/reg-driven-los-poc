"""A stale grouped FCA disclosure is shown as review rather than a sendable act."""

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from los.operations import open_session
from los.services.closing_groups import record_group
from tests.api.test_a13_n04 import closing_group_notice_fixture
from tests.notices.test_n04_n11 import key, put
from tests.web.conftest import sign_in


def test_shared_group_n04_screen_hides_send_when_allocation_needs_review(client, db_path):
    closing_group_notice_fixture.__wrapped__(SimpleNamespace(db=db_path))
    with open_session(db_path) as rt:
        put(rt, "application_party", "AP1", "role", "borrower")
        put(rt, "application_party", "AP1", "signs_note", True)
        key(rt, "pricing_terms", "PT2", credit_request_id="CR2")
        put(rt, "pricing_terms", "PT2", "rate_type", "fixed")
        put(rt, "pricing_terms", "PT2", "note_rate", Decimal("7.250"))
        put(rt, "pricing_terms", "PT2", "rate_set_date", date(2027, 2, 20))
        record_group(
            rt,
            "APP1",
            borrower_party_id="P1",
            closing_date=date(2027, 4, 1),
            closing_evidence="planned closing",
            members=[
                {"credit_request_id": x, "stock_requirement": "required", "stock_evidence": "stock record"}
                for x in ("CR1", "CR2")
            ],
            costs=[{"kind": "stock", "amount": "300.00", "description": "stock", "source_reference": "stock doc"}],
            by="u-officer",
        )
        put(rt, "credit_request", "CR2", "requested_amount", Decimal("250000.00"))
    sign_in(client, "u-officer")
    page = client.get("/applications/APP1/notices")
    assert page.status_code == 200, page.text
    assert "Review the information before sending." in page.text
    assert 'action="/applications/APP1/notices/N-04/send"' not in page.text
    assert "/applications/APP1/notices/N-04/preview?credit_request_id=" in page.text
    with open_session(db_path) as rt:
        put(rt, "application", "APP1", "notice_recipient_party_id", "not-an-applicant")
    page = client.get("/applications/APP1/notices")
    assert page.status_code == 200
    assert "Review the information before sending." in page.text
    assert 'action="/applications/APP1/notices/N-04/send"' not in page.text
