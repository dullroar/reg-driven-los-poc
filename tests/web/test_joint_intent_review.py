"""Joint-intent entry and demo exception review through browser forms."""

import json

from tests.api.conftest import Api
from tests.api.test_decisions import APP, OFFICER
from tests.api.test_joint_intent_offer import add_joint_applicant, ready_joint_offer
from tests.web.conftest import sign_in


def test_joint_intent_late_browser_review_is_not_treated_as_proof(client, db_path):
    api = Api(client, db_path)
    ready_joint_offer(api, db_path)
    second = add_joint_applicant(api, db_path)
    sign_in(client, OFFICER)
    edit = client.get(f"/e/application/{APP}/edit")
    assert "applicant_party_ids" in edit.text and "original joint intent" in edit.text
    value = {
        "method": "signed_joint_application_form",
        "date": "2027-02-27",
        "applicant_party_ids": ["s01-party-1", second],
        "reference": "joint signed form",
    }
    saved = client.post(
        f"/e/application/{APP}/edit", data={"v_joint_intent_evidence": json.dumps(value), "source": "document"}
    )
    assert saved.status_code == 303, saved.text
    assert client.post(f"/applications/{APP}/determinations/run").status_code == 303
    items = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    rule = next(item for item in items if item["rule_id"] == "G-03")
    assert rule["outcome"] == "late_joint_intent"
    base = f"/applications/{APP}/determinations/{rule['determination_id']}"
    page = client.get(base).text
    assert 'value="late_demo_exception"' in page
    assert 'value="joint_intent_proved"' not in page
    assert "does not establish joint intent" in page
    asked = client.post(f"{base}/override", data={"outcome": "late_demo_exception", "reason": "Demo review."})
    assert asked.status_code == 303, asked.text
    sign_in(client, "u-appr1")
    import re

    override = re.search(r"/overrides/(\d+)/approve", client.get(base).text).group(1)
    assert client.post(f"{base}/overrides/{override}/approve", data={}).status_code == 303
    sign_in(client, "u-exam")
    page = client.get(base).text
    assert "does not prove joint intent at application" in page and "clear the closing check" in page
    history = client.get(f"/e/application/{APP}/joint_intent_evidence/history")
    assert history.status_code == 200 and "joint signed form" in history.text
