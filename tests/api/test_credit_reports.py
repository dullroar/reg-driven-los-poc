"""The credit report operations over HTTP, with no screen (finding F-17)."""

import pytest

OFFICER = "u-officer"


def applicant(api, tax_id: str = "000-00-0720") -> tuple[str, str]:
    created = api.post("/applications", {"channel": "in_person"}, OFFICER)
    assert created.status_code == 200, created.text
    application_id = created.json()["application_id"]
    body = {
        "party": {"party_kind": "individual", "legal_name": "Casey Testfield", "tax_id": tax_id},
        "role": "applicant",
        "liability": "primary",
        "signs_note": True,
    }
    added = api.post(f"/applications/{application_id}/parties", body, OFFICER)
    assert added.status_code == 200, added.text
    return application_id, added.json()["party_id"]


def pull(api, party_id: str, application_id: str, user: str | None = OFFICER):
    body = {"permissible_purpose": "credit_transaction", "application_id": application_id}
    return api.post(f"/parties/{party_id}/credit-reports/pull", body, user)


@pytest.mark.operation("credit_reports.pull", "credit_reports.list")
@pytest.mark.spec("020", "171", "172")
@pytest.mark.parametrize("user", [OFFICER, "u-csr"])
def test_pull_and_list(api, user):
    application_id, party_id = applicant(api)
    assert api.get(f"/parties/{party_id}/credit-reports", user).json() == {"items": []}
    first = pull(api, party_id, application_id, user)
    assert first.status_code == 200, first.text
    assert first.json()["score"] == 720
    second = pull(api, party_id, application_id, user)
    assert second.json()["score"] == 720

    listed = api.get(f"/parties/{party_id}/credit-reports", user)
    assert listed.status_code == 200, listed.text
    items = listed.json()["items"]
    assert [item["credit_report_id"] for item in items] == [
        first.json()["credit_report_id"],
        second.json()["credit_report_id"],
    ]
    report = items[0]
    assert report["cra_name"] == "Dewey, Scorem & Howe Credit Bureau"
    assert report["cra_address"] == "1 Algorithm Way, Nowhere, IA 50000"
    assert report["cra_phone"] == "515-555-0100"
    assert report["permissible_purpose"] == "credit_transaction"
    assert report["source"] == "third_party"
    assert report["used_in_decision"] == "Unknown"
    assert report["used_in_pricing"] == "Unknown"
    (score,) = report["scores"]
    assert score["credit_score_id"] == first.json()["credit_score_id"]
    assert (score["score"], score["range_low"], score["range_high"]) == (720, 300, 850)
    assert (score["model_name"], score["model_version"]) == ("DSH Score", "1.0")
    assert score["score_date"] == "2027-03-01"
    assert len(score["key_factors"]) == 4
    assert all(factor["code"] and factor["text"] for factor in score["key_factors"])


@pytest.mark.operation("credit_reports.pull")
def test_pull_refusals(api):
    application_id, party_id = applicant(api)
    other_application, _ = applicant(api)
    assert pull(api, "nothing", application_id).status_code == 404
    assert pull(api, party_id, "nothing").status_code == 404
    assert pull(api, party_id, application_id, None).status_code == 401
    assert api.post(f"/parties/{party_id}/credit-reports/pull", {}, OFFICER).status_code == 400
    for user in ("u-uw1", "u-comp", "u-exam", "u-appraiser"):
        refused = pull(api, party_id, application_id, user)
        assert (refused.status_code, refused.json()["error"]["code"]) == (403, "role"), user

    not_on_it = pull(api, party_id, other_application)
    assert (not_on_it.status_code, not_on_it.json()["error"]["code"]) == (422, "invalid_fact")
    entity = pull(api, "inst-party-appraiser", application_id)
    assert (entity.status_code, entity.json()["error"]["code"]) == (422, "invalid_fact")
    assert api.get(f"/parties/{party_id}/credit-reports", OFFICER).json() == {"items": []}


@pytest.mark.operation("credit_reports.pull")
def test_a_refusal_does_not_show_the_tax_id(api):
    application_id, party_id = applicant(api, "12-3")
    refused = pull(api, party_id, application_id)
    assert refused.status_code == 422, refused.text
    assert "12-3" not in refused.text


@pytest.mark.operation("credit_reports.list")
def test_list_refusals(api):
    _, party_id = applicant(api)
    assert api.get("/parties/nothing/credit-reports", OFFICER).status_code == 404
    refused = api.get(f"/parties/{party_id}/credit-reports", "u-appraiser")
    assert (refused.status_code, refused.json()["error"]["code"]) == (403, "role")
    assert api.get(f"/parties/{party_id}/credit-reports", "u-exam").status_code == 200
