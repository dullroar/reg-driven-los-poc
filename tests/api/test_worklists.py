"""The work lists of a user over HTTP, with no screen (finding F-15)."""

import pytest

from los.operations import open_session
from los.workflow.events import record_event
from los.workflow.states import transition
from tests.api.test_applications import add_minimum

OFFICER = "u-officer"
APPRAISER = "u-appraiser"
PATH = "/worklists/mine"
APPRAISER_PARTY = "inst-party-appraiser"


def sections(api, user: str) -> dict:
    response = api.get(PATH, user)
    assert response.status_code == 200, response.text
    return {item["section_id"]: item for item in response.json()["sections"]}


def new_application(api, user: str = OFFICER) -> str:
    response = api.post("/applications", {"channel": "in_person"}, user)
    assert response.status_code == 200, response.text
    return response.json()["application_id"]


def ids(section: dict) -> list[str]:
    return [row["application_id"] for row in section["rows"]]


@pytest.mark.operation("worklists.mine")
@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("loan_officer", ["officer"]),
        ("customer_service_rep", ["representative"]),
        ("underwriter", ["analyst"]),
        ("approver", ["approver"]),
        ("closer", ["closer"]),
        ("funding_authorizer", ["authorizer"]),
        ("funding_releaser", ["releaser"]),
        ("compliance", ["compliance"]),
        ("examiner", ["compliance"]),
        ("administrator", []),
    ],
)
def test_each_role_gets_the_sections_of_the_role(api, user_with, role, expected):
    assert list(sections(api, user_with(role))) == expected


@pytest.mark.operation("worklists.mine")
def test_the_officer_and_the_representative_see_their_own_work(api):
    mine = new_application(api)
    other = new_application(api, "u-officer2")
    assigned = api.post(f"/applications/{mine}/assignment", {"assigned_csr_user_id": "u-csr"}, OFFICER)
    assert assigned.status_code == 200, assigned.text
    marked = api.post(f"/applications/{mine}/incomplete", {"missing_items": ["tax return"]}, "u-csr")
    assert marked.status_code == 200, marked.text

    officer = sections(api, OFFICER)["officer"]
    assert ids(officer) == [mine]
    row = officer["rows"][0]
    assert row["status"] == "incomplete"
    assert row["application_number"].startswith("A-2027-")
    assert row["next_deadline"]["due_at"]
    assert ids(sections(api, "u-officer2")["officer"]) == [other]

    representative = sections(api, "u-csr")["representative"]
    assert ids(representative) == [mine]
    assert representative["rows"][0]["missing_items"] is True


@pytest.mark.operation("worklists.mine")
def test_an_application_in_underwriting_goes_to_the_analyst_and_then_the_approver(api):
    application_id = new_application(api)
    add_minimum(api, application_id)
    done = api.post(f"/applications/{application_id}/complete", {}, OFFICER)
    assert done.status_code == 200, done.text
    analyst = sections(api, "u-uw1")["analyst"]
    assert application_id in ids(analyst)
    assert analyst["rows"][ids(analyst).index(application_id)]["days_since_complete"] == 0
    assert application_id not in ids(sections(api, "u-appr1")["approver"])
    standards = [{"standard": "repayment", "measured": "1.4", "threshold": "1.2", "met": True}]
    recorded = api.post(f"/applications/{application_id}/underwriting/standards", {"standards": standards}, "u-uw1")
    assert recorded.status_code == 200, recorded.text
    assert application_id in ids(sections(api, "u-appr1")["approver"])


@pytest.mark.operation("worklists.mine")
def test_the_appraiser_sees_the_order_and_no_credit_data(api):
    ordered = api.post("/collateral/s01-col-1/valuations", {"evaluator_party_id": APPRAISER_PARTY}, OFFICER)
    assert ordered.status_code == 200, ordered.text
    found = sections(api, APPRAISER)["appraiser"]
    assert [row["valuation_id"] for row in found["rows"]] == [ordered.json()["valuation_id"]]
    row = found["rows"][0]
    assert row["application_id"] == "s01-app-1"
    assert row["collateral"]
    assert "requested_amount" not in row
    assert "status" not in row
    assert "worst_mark" not in row
    assert "status" not in [column["key"] for column in found["columns"]]


@pytest.mark.operation("worklists.mine")
def test_the_rows_of_a_list_are_in_the_order_of_the_application_numbers(api):
    made = [new_application(api) for _ in range(6)]
    rows = sections(api, OFFICER)["officer"]["rows"]
    assert set(made) <= {row["application_id"] for row in rows}
    numbers = [row["application_number"] for row in rows if row["application_id"] in made]
    assert numbers == sorted(numbers)


@pytest.mark.operation("worklists.mine")
def test_the_operation_needs_a_user(api):
    assert api.get(PATH).status_code == 401


@pytest.mark.operation("worklists.mine")
def test_a_notice_that_is_due_stays_on_the_list_of_a_denied_application(api):
    application_id = new_application(api)
    api.post(f"/applications/{application_id}/assignment", {"assigned_csr_user_id": "u-csr"}, OFFICER)
    add_minimum(api, application_id)
    assert api.post(f"/applications/{application_id}/complete", {}, OFFICER).status_code == 200
    with open_session(api.db) as rt:
        transition(rt, application_id, "denied", by=OFFICER)
    found = sections(api, "u-csr")["representative"]
    row = found["rows"][ids(found).index(application_id)]
    assert row["status"] == "denied"
    due = {item["deadline_rule_id"] for item in row["notices_due"]}
    assert {"DL-08", "DL-08 regime b"} & due
    with open_session(api.db) as rt:
        record_event(rt, application_id, "EV-11", by=OFFICER)
    after = sections(api, "u-csr")["representative"]
    left = [item for r in after["rows"] if r["application_id"] == application_id for item in r["notices_due"]]
    assert not {"DL-08", "DL-08 regime b"} & {item["deadline_rule_id"] for item in left}
