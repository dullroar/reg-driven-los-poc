"""An application screen distinguishes a current shared-cost rate from one that needs review."""

import pytest

from los.operations import all_operations
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems, visible_text

APP = "/applications/s01-app-1"
OFFICER = "u-officer"


@pytest.fixture(scope="module", autouse=True)
def operation_reference_loaders():
    # Register the stored event types before the isolated web database loads reference data.
    all_operations()


def _post(client, path, body):
    response = client.post(f"/api/v1{path}", json=body, headers={"X-LOS-User": OFFICER})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.spec("AR-09", "AT-35")
def test_shared_rate_on_screen_requires_a_current_group(client):
    def loan(amount):
        return _post(
            client,
            f"{APP}/credit-requests",
            {
                "facts": {
                    "credit_form": "closed_end",
                    "product_id": "operating_line",
                    "requested_amount": amount,
                    "term_months": 12,
                    "payment_frequency": "annual",
                },
                "purposes": [
                    {"use_of_proceeds": "operating_inputs", "purpose_class": "agricultural", "amount": amount}
                ],
            },
        )["credit_request_id"]

    first, second = loan("100000.00"), loan("300000.00")
    _post(
        client,
        f"{APP}/closing-groups",
        {
            "borrower_party_id": "s01-party-1",
            "closing_date": "2027-06-01",
            "closing_evidence": "Two requests on the same planned closing instruction.",
            "members": [
                {"credit_request_id": request, "stock_requirement": "not_required", "stock_evidence": "Terms on file"}
                for request in (first, second)
            ],
            "costs": [
                {
                    "kind": "origination",
                    "amount": "1000.00",
                    "description": "Shared origination charge",
                    "source_reference": "Shared closing estimate item A",
                    "paid_by": "applicant",
                    "paid_to_category": "creditor",
                    "one_time_loan_making_charge": True,
                }
            ],
        },
    )
    _post(client, f"/credit-requests/{first}/pricing", {"terms": {"note_rate": "6.500", "rate_type": "fixed"}})
    sign_in(client, OFFICER)
    before = client.get(APP)
    assert before.status_code == 200 and screen_problems(before.text) == []
    # The note yields 106500 and the proceeds are 99750 after the first 250 share.
    assert "6.767" in visible_text(before.text)
    assert "Includes the share of costs for the planned closing" in visible_text(before.text)
    notices = client.get(f"{APP}/notices")
    assert notices.status_code == 200 and screen_problems(notices.text) == []
    assert notices.text.count(f'action="{APP}/notices/N-04/send"') == 1  # Only the priced request is ready.
    preview = client.get(f"{APP}/notices/N-04/preview", params={"credit_request_id": first})
    assert preview.status_code == 200 and "Effective interest rate: 6.767 percent." in preview.text
    sent = client.post(
        f"{APP}/notices/N-04/send",
        data={"method": "us_mail", "recipient_party_id": "s01-party-1", "credit_request_id": first},
    )
    assert sent.status_code == 303, sent.text

    _post(
        client,
        f"/entities/credit_request/{second}/facts",
        {"values": {"approved_amount": "350000.00"}, "source": "staff_observed"},
    )
    after = client.get(APP)
    assert after.status_code == 200 and screen_problems(after.text) == []
    assert "Review shared closing costs before using the effective interest rate" in visible_text(after.text)
    assert "6.767" not in visible_text(after.text)
    stale_notices = client.get(f"{APP}/notices")
    assert stale_notices.status_code == 200 and screen_problems(stale_notices.text) == []
    assert "Review the information before sending" in visible_text(stale_notices.text)
    assert f'action="{APP}/notices/N-04/send"' not in stale_notices.text
