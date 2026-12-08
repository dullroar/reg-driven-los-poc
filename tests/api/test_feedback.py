"""Feedback from a tester, over HTTP with no screen (step h02-feedback)."""

import json
import re
from datetime import datetime

import pytest

from los.db.connection import connect
from los.operations import all_operations

EXAMINER = "u-exam"
DEMO_DAY = "2027-03-01"
BODY = {
    "kind": "not clear",
    "page": "/start",
    "did": "I opened the page.",
    "expected": "A list of my work.",
    "happened": "The page showed no list. Zoë",
}


def _rows(api) -> list:
    conn = connect(api.db)
    try:
        return conn.execute("SELECT * FROM feedback ORDER BY feedback_id").fetchall()
    finally:
        conn.close()


def _record(api, user: str, **changes):
    return api.post("/feedback", {**BODY, **changes}, user)


@pytest.mark.operation("feedback.record")
def test_a_record_holds_the_person_the_page_and_two_times(api):
    response = _record(api, "u-officer")
    assert response.status_code == 200, response.text
    (row,) = _rows(api)
    assert response.json() == {"feedback_id": row["feedback_id"]}
    assert (row["user_id"], row["page"], row["kind"]) == ("u-officer", "/start", "not clear")
    assert json.loads(row["roles"]) == ["loan_officer"]
    assert (row["did"], row["expected"], row["happened"]) == (BODY["did"], BODY["expected"], BODY["happened"])
    assert row["application_id"] is None
    assert row["demo_at"].startswith(DEMO_DAY)
    # The time of the computer is not the demonstration time.
    assert not row["recorded_at"].startswith(DEMO_DAY)
    assert datetime.fromisoformat(row["recorded_at"]).utcoffset() is not None


@pytest.mark.operation("feedback.record")
def test_each_role_can_record(api):
    users = {role: item["user_id"] for item in api.get("/users").json()["items"] for role in item["roles"]}
    roles = [item["role"] for item in api.get("/roles").json()["items"]]
    for role in roles:
        response = _record(api, users[role])
        assert response.status_code == 200, (role, response.text)
    assert len(_rows(api)) == len(roles)


@pytest.mark.operation("feedback.record")
def test_the_examiner_records_feedback_and_calls_no_other_post_operation(api):
    assert _record(api, EXAMINER).status_code == 200
    others = [op for op in all_operations() if op.method == "POST" and op.name != "feedback.record"]
    assert others
    for op in others:
        response = api.post(re.sub(r"\{[^}]+\}", "none", op.path), {}, EXAMINER)
        assert (response.status_code, response.json()["error"]["code"]) == (403, "role"), op.name
    assert [op.name for op in all_operations() if op.read_only_allowed] == ["feedback.record"]


@pytest.mark.operation("feedback.record", "applications.create")
def test_the_application_comes_from_the_address_of_the_page(api):
    application_id = api.post("/applications", {"channel": "in_person"}, "u-officer").json()["application_id"]
    assert _record(api, "u-officer", page=f"/applications/{application_id}/parties?x=1").status_code == 200
    assert _record(api, "u-officer", page="/applications/new").status_code == 200
    assert [row["application_id"] for row in _rows(api)] == [application_id, None]


@pytest.mark.operation("feedback.record")
def test_one_text_is_enough(api):
    body = {"kind": "idea", "page": "/", "expected": "A search field."}
    assert api.post("/feedback", body, "u-csr").status_code == 200
    (row,) = _rows(api)
    assert (row["did"], row["expected"], row["happened"]) == ("", "A search field.", "")


@pytest.mark.operation("feedback.record")
@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"kind": "praise"}, "kind"),
        ({"page": "https://example.org/"}, "page"),
        ({"page": "//example.org/"}, "page"),
        ({"did": " ", "expected": "", "happened": ""}, "did"),
        ({"happened": "x" * 4001}, "happened"),
    ],
)
def test_a_value_that_is_not_valid_is_refused(api, changes, field):
    response = _record(api, "u-officer", **changes)
    assert response.status_code == 422, response.text
    assert field in response.json()["error"]["fields"]
    assert _rows(api) == []


@pytest.mark.operation("feedback.record")
def test_a_record_needs_a_user(api):
    assert api.post("/feedback", BODY).status_code == 401


@pytest.mark.operation("feedback.list")
@pytest.mark.parametrize("role", ["administrator", "compliance"])
def test_the_list_gives_names_newest_first(api, role, user_with):
    _record(api, EXAMINER, did="First.")
    _record(api, "u-officer", did="Second.")
    response = api.get("/feedback", user_with(role))
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [item["did"] for item in items] == ["Second.", "First."]
    assert items[1]["user_name"] and items[1]["role_labels"] == ["Examiner"]
    assert items[1]["user_id"] == EXAMINER
    assert items[1]["application_id"] is None and items[1]["application_number"] is None


@pytest.mark.operation("feedback.list")
@pytest.mark.parametrize("user", ["u-officer", EXAMINER, "u-appraiser"])
def test_the_list_is_only_for_the_administrator_and_compliance(api, user):
    response = api.get("/feedback", user)
    assert (response.status_code, response.json()["error"]["code"]) == (403, "role")
