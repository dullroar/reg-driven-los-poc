"""Valuation actions track authorized roles and completed/relied state."""

import pytest

from tests.web.conftest import sign_in
from tests.web.test_appraiser import BASE, order


@pytest.mark.parametrize(
    ("role", "order_visible", "complete_visible", "rely_visible"),
    [
        ("loan_officer", True, True, False),
        ("customer_service_rep", True, True, False),
        ("underwriter", False, False, True),
        ("approver", False, False, True),
        ("compliance", False, False, False),
        ("examiner", False, False, False),
    ],
)
def test_hidden_valuation_actions_follow_operation_roles(
    client, user_with, role, order_visible, complete_visible, rely_visible
):
    valuation = order(client)
    sign_in(client, user_with(role))
    page = client.get(BASE)
    assert page.status_code == 200
    assert (
        ('action="' + BASE + '/order"') in page.text
        if order_visible
        else ('action="' + BASE + '/order"') not in page.text
    )
    assert (f'action="{BASE}/{valuation}/complete"' in page.text) is complete_visible
    assert (f'action="{BASE}/{valuation}/rely-on"' in page.text) is rely_visible


def test_relied_valuation_is_named_and_repeat_action_hidden(client, user_with):
    valuation = order(client)
    sign_in(client, user_with("underwriter"))
    assert f'action="{BASE}/{valuation}/rely-on"' in client.get(BASE).text
    assert client.post(f"{BASE}/{valuation}/rely-on").status_code == 303
    page = client.get(BASE).text
    assert "Relied on" in page
    assert f'action="{BASE}/{valuation}/rely-on"' not in page


def test_hidden_completed_data_entry_valuation_has_no_second_record_form(client, user_with, db_path):
    valuation = order(client)
    sign_in(client, user_with("loan_officer"))
    result = client.post(
        f"{BASE}/{valuation}/complete",
        data={
            "v_valuation_kind": "applicant_estimate",
            "v_value": "240000.00",
            "v_value_basis": "as_is",
            "v_effective_date": "2027-02-28",
            "v_report_date": "2027-02-28",
        },
    )
    assert result.status_code == 303, result.text
    page = client.get(BASE).text
    assert "240,000.00 USD" in page
    assert f'action="{BASE}/{valuation}/complete"' not in page
    correction = client.post(
        f"{BASE}/{valuation}/complete",
        data={
            "v_valuation_kind": "applicant_estimate",
            "v_value": "245000.00",
            "v_value_basis": "as_is",
            "v_effective_date": "2027-02-28",
            "v_report_date": "2027-02-28",
        },
    )
    assert correction.status_code == 422
    from fastapi.testclient import TestClient

    from los.api.app import create_api_app
    from tests.web.conftest import REFERENCE_DIR

    api = TestClient(create_api_app(db_path, REFERENCE_DIR))
    raw = api.post(
        f"/api/v1/valuations/{valuation}/complete",
        json={"facts": {"valuation_kind": "applicant_estimate", "value": "245000.00"}},
        headers={"X-LOS-User": "u-officer"},
    )
    assert raw.status_code == 422
    assert "reason for the change" in raw.text
    assert "240,000.00 USD" in client.get(BASE).text


def test_hidden_actions_still_enforce_server_operation_roles(client, user_with):
    valuation = order(client)
    sign_in(client, user_with("loan_officer"))
    assert client.post(f"{BASE}/{valuation}/rely-on").status_code == 403
    sign_in(client, user_with("underwriter"))
    assert (
        client.post(
            f"{BASE}/{valuation}/complete", data={"v_valuation_kind": "applicant_estimate", "v_value": "240000.00"}
        ).status_code
        == 403
    )
