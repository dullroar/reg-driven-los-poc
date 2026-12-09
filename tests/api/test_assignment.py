"""The loan officer and the customer service representative of an application (F-22, requirement 028)."""

import pytest

import los.services.intake  # noqa: F401 - registers the loader of the event types before the fixture loads the data

OFFICER = "u-officer"
OFFICER2 = "u-officer2"
CSR = "u-csr"
COMPLIANCE = "u-comp"
UNDERWRITER = "u-uw1"


def create(api, user: str) -> str:
    response = api.post("/applications", {"channel": "in_person"}, user)
    assert response.status_code == 200, response.text
    return response.json()["application_id"]


def row_of(api, application_id: str) -> dict:
    items = api.get("/applications", COMPLIANCE).json()["items"]
    return next(item for item in items if item["application_id"] == application_id)


def assign(api, application_id: str, body: dict, user: str = OFFICER):
    return api.post(f"/applications/{application_id}/assignment", body, user)


def listed(api, user: str, **query) -> set[str]:
    response = api.get("/applications", user, **query)
    assert response.status_code == 200, response.text
    return {item["application_id"] for item in response.json()["items"]}


@pytest.mark.spec("028")
@pytest.mark.operation("applications.create", "applications.list")
def test_a_loan_officer_who_takes_an_application_is_its_officer(api):
    row = row_of(api, create(api, OFFICER))
    assert (row["assigned_officer_user_id"], row["assigned_officer_name"]) == (OFFICER, "Olivia Oakridge")
    assert (row["assigned_csr_user_id"], row["assigned_csr_name"]) == (None, None)


@pytest.mark.spec("028")
@pytest.mark.operation("applications.create", "applications.list")
def test_a_representative_who_takes_an_application_is_not_its_officer(api):
    row = row_of(api, create(api, CSR))
    assert (row["assigned_csr_user_id"], row["assigned_csr_name"]) == (CSR, "Cora Sorrel")
    assert (row["assigned_officer_user_id"], row["assigned_officer_name"]) == (None, None)


@pytest.mark.spec("028")
@pytest.mark.operation("applications.list")
def test_each_officer_sees_their_own_open_applications(api):
    mine, closed = create(api, OFFICER), create(api, OFFICER)
    theirs = create(api, OFFICER2)
    assert api.post(f"/applications/{closed}/withdraw", {}, OFFICER).status_code == 200
    assert listed(api, OFFICER, assigned_to="me", open="true") == {mine}
    assert listed(api, OFFICER2, assigned_to="me", open="true") == {theirs}
    assert listed(api, OFFICER, assigned_to="me") == {mine, closed}
    assert listed(api, COMPLIANCE, assigned_to=OFFICER2) == {theirs}
    everything = listed(api, COMPLIANCE)
    assert listed(api, COMPLIANCE, open="true") == everything - {closed}
    assert listed(api, COMPLIANCE, open="false") == everything


@pytest.mark.operation("applications.list")
def test_assigned_to_matches_the_representative_too(api):
    application_id = create(api, CSR)
    assert listed(api, CSR, assigned_to="me") == {application_id}


@pytest.mark.operation("applications.list")
def test_a_bad_open_filter_is_refused(api):
    response = api.get("/applications", OFFICER, open="yes")
    assert response.status_code == 400
    assert "open" in response.json()["error"]["fields"]


@pytest.mark.spec("028")
@pytest.mark.operation("applications.assign")
@pytest.mark.parametrize("user", [OFFICER, CSR, COMPLIANCE])
def test_assign_sets_one_or_both_users(api, user):
    application_id = create(api, CSR)
    response = assign(api, application_id, {"assigned_officer_user_id": OFFICER2}, user)
    assert response.status_code == 200, response.text
    assert response.json() == {
        "ok": True,
        "application_id": application_id,
        "assigned_officer_user_id": OFFICER2,
        "assigned_csr_user_id": CSR,
    }
    both = {"assigned_officer_user_id": OFFICER, "assigned_csr_user_id": CSR, "change_reason": "New officer."}
    assert assign(api, application_id, both, user).status_code == 200
    assert row_of(api, application_id)["assigned_officer_name"] == "Olivia Oakridge"


@pytest.mark.spec("028")
@pytest.mark.operation("applications.assign", "facts.history")
def test_a_change_needs_a_reason_and_keeps_the_history(api):
    application_id = create(api, OFFICER)
    refused = assign(api, application_id, {"assigned_officer_user_id": OFFICER2, "change_reason": "  "})
    assert (refused.status_code, refused.json()["error"]["code"]) == (422, "invalid_fact")
    assert row_of(api, application_id)["assigned_officer_user_id"] == OFFICER
    body = {"assigned_officer_user_id": OFFICER2, "change_reason": "Olivia is on leave."}
    assert assign(api, application_id, body, COMPLIANCE).status_code == 200
    path = f"/entities/application/{application_id}/facts/assigned_officer_user_id/history"
    old, new = api.get(path, COMPLIANCE).json()["items"]
    assert (old["value"], old["changed_by"], old["change_reason"]) == (OFFICER, COMPLIANCE, "Olivia is on leave.")
    assert (new["value"], new["collected_by"]) == (OFFICER2, COMPLIANCE)


@pytest.mark.spec("028")
@pytest.mark.operation("applications.assign")
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("assigned_officer_user_id", CSR),
        ("assigned_officer_user_id", "nobody"),
        ("assigned_csr_user_id", OFFICER),
        ("assigned_csr_user_id", ""),
    ],
)
def test_a_user_without_the_right_role_is_refused(api, field, value):
    application_id = create(api, OFFICER)
    # The other value is good: nothing at all is written.
    good = {"assigned_csr_user_id": CSR} if field == "assigned_officer_user_id" else {}
    response = assign(api, application_id, {**good, field: value, "change_reason": "Test."})
    assert response.status_code == 422, response.text
    assert f"application.{field}" in response.json()["error"]["fields"]
    row = row_of(api, application_id)
    assert (row["assigned_officer_user_id"], row["assigned_csr_user_id"]) == (OFFICER, None)


@pytest.mark.operation("applications.assign")
def test_assign_refusals(api):
    application_id = create(api, OFFICER)
    assert assign(api, application_id, {}).status_code == 400
    assert assign(api, "nothing", {"assigned_csr_user_id": CSR}).status_code == 404
    wrong_role = assign(api, application_id, {"assigned_csr_user_id": CSR}, UNDERWRITER)
    assert (wrong_role.status_code, wrong_role.json()["error"]["code"]) == (403, "role")


@pytest.mark.spec("028")
@pytest.mark.operation("facts.record")
def test_facts_record_does_not_go_around_the_assignment_rule(api):
    application_id = create(api, OFFICER)
    path = f"/entities/application/{application_id}/facts"
    body = {"values": {"assigned_officer_user_id": CSR}, "source": "staff_observed", "change_reason": "Test."}
    response = api.post(path, body, UNDERWRITER)
    assert (response.status_code, response.json()["error"]["code"]) == (422, "invalid_fact")
    assert row_of(api, application_id)["assigned_officer_user_id"] == OFFICER
    # A form sends each current value again. A value that does not change is not refused.
    same = {"values": {"assigned_officer_user_id": OFFICER, "assigned_csr_user_id": ""}, "source": "staff_observed"}
    assert api.post(path, same, UNDERWRITER).status_code == 200
