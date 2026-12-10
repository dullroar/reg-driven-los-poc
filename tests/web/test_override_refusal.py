"""Refusal review, history and URL association through the web forms."""

import re

from tests.web.conftest import sign_in
from tests.web.test_compliance import APP, APPROVER, OFFICER, first_determination, run_rules


def test_override_refusal_web_preserves_prior_approval_and_examiner_history(client):
    sign_in(client, OFFICER)
    run_rules(client)
    determination = first_determination(client, "AR-03")
    base = f"{APP}/determinations/{determination}"
    assert (
        client.post(
            f"{base}/override", data={"outcome": "exempt_business_or_agricultural_purpose", "reason": "First request."}
        ).status_code
        == 303
    )
    sign_in(client, APPROVER)
    page = client.get(base).text
    first = re.search(r"/overrides/(\d+)/approve", page).group(1)
    assert client.post(f"{base}/overrides/{first}/approve", data={}).status_code == 303
    sign_in(client, OFFICER)
    assert client.post(f"{base}/override", data={"outcome": "covered", "reason": "Second request."}).status_code == 303
    page = client.get(base).text
    assert "Refuse the override" not in page
    sign_in(client, APPROVER)
    page = client.get(base).text
    second = re.search(r"/overrides/(\d+)/refuse", page).group(1)
    assert (
        client.post(f"{base}/overrides/{second}/refuse", data={"reason": "Evidence is insufficient."}).status_code
        == 303
    )
    page = client.get(base).text
    assert "Refused by" in page and "Evidence is insufficient." in page
    assert "Outcome after the override" in page and "Exempt business or agricultural purpose" in page
    assert f"/overrides/{second}/refuse" not in page
    sign_in(client, "u-exam")
    page = client.get(base).text
    assert "Evidence is insufficient." in page and "Refuse the override" not in page
    assert "Evidence is insufficient." in client.get(f"{APP}/compliance-file").text
    board = client.get("/reports/overrides?period_start=2020-01-01&period_end=2040-12-31")
    assert board.status_code == 200 and "Evidence is insufficient." in board.text


def test_override_refusal_web_rejects_forged_scope(client):
    sign_in(client, OFFICER)
    run_rules(client)
    determination = first_determination(client)
    other = first_determination(client, "AR-03")
    base = f"{APP}/determinations/{determination}"
    assert client.post(f"{base}/override", data={"outcome": "consumer", "reason": "Review."}).status_code == 303
    sign_in(client, APPROVER)
    override = re.search(r"/overrides/(\d+)/refuse", client.get(base).text).group(1)
    for url in (
        f"{APP}/determinations/{other}/overrides/{override}/refuse",
        f"/applications/s07-app/determinations/{determination}/overrides/{override}/refuse",
        f"{APP}/determinations/{other}/overrides/{override}/approve",
    ):
        assert client.post(url, data={"reason": "Forged."}).status_code == 404
    assert "Waits for approval" in client.get(base).text


def test_override_refusal_web_final_file_and_separation_of_duties(client, db_path):
    from tests.api.test_decisions import set_status

    sign_in(client, APPROVER)
    run_rules(client)
    determination = first_determination(client)
    base = f"{APP}/determinations/{determination}"
    assert client.post(f"{base}/override", data={"outcome": "consumer", "reason": "Review."}).status_code == 303
    sign_in(client, "u-comp")
    page = client.get(base).text
    override = re.search(r"/overrides/(\d+)/refuse", page).group(1)
    sign_in(client, APPROVER)
    assert client.post(f"{base}/overrides/{override}/refuse", data={"reason": "Self."}).status_code == 403
    set_status(db_path, "denied")
    sign_in(client, "u-comp")
    page = client.get(base).text
    assert "Refuse the override" in page and "Approve the override" not in page
    assert client.post(f"{base}/overrides/{override}/refuse", data={"reason": "No support."}).status_code == 303
    assert "No support." in client.get(base).text
