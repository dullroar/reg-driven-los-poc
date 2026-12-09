"""Job roles over HTTP, with no screen: labels, the linked party and the read-only rule (step c01-roles)."""

import re

import pytest

from los.operations import all_operations
from los.operations.registry import REGISTRY

EXAMINER = "u-exam"
READ_ONLY_TEXT = "can only read"
NEW_ROLES = {"customer_service_rep": "u-csr", "appraiser": "u-appraiser", "examiner": EXAMINER}


def _url(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "none", path)


@pytest.mark.operation("system.roles")
def test_system_roles_is_public_and_gives_labels(api):
    response = api.get("/roles")
    assert response.status_code == 200
    items = {item["role"]: item for item in response.json()["items"]}
    assert len(items) == 11
    assert items["loan_officer"]["label"] == "Loan Officer"
    assert items["underwriter"]["label"] == "Credit Analyst"
    assert [role for role, item in items.items() if item["read_only"]] == ["examiner"]
    assert all(item["description"] for item in items.values())


@pytest.mark.operation("users.list", "users.get")
def test_users_give_the_role_labels_and_the_party(api):
    items = {item["user_id"]: item for item in api.get("/users").json()["items"]}
    for role, user_id in NEW_ROLES.items():
        assert items[user_id]["roles"] == [role]
    assert items["u-officer2"]["role_labels"] == ["Loan Officer"]
    assert items["u-csr"]["role_labels"] == ["Customer Service Representative"]
    assert items["u-officer"]["party_id"] is None
    appraiser = api.get("/users/u-appraiser").json()
    assert appraiser["role_labels"] == ["Appraiser"]
    assert appraiser["party_id"] == "inst-party-appraiser"


def test_the_examiner_is_refused_on_each_post_operation(api):
    # The one exception records feedback about a page. `tests/api/test_feedback.py` proves it.
    posts = [op for op in all_operations() if op.method == "POST" and op.name != "feedback.record"]
    assert posts
    for op in posts:
        response = api.post(_url(op.path), {}, user=EXAMINER)
        assert response.status_code == 403, op.name
        error = response.json()["error"]
        assert error["code"] == "role", op.name
        assert READ_ONLY_TEXT in error["message"], op.name


def test_the_examiner_is_not_refused_for_that_reason_on_a_get_operation(api):
    gets = [op for op in all_operations() if op.method == "GET"]
    assert gets
    for op in gets:
        response = api.get(_url(op.path), user=EXAMINER)
        assert READ_ONLY_TEXT not in response.text, op.name


def test_a_post_operation_can_allow_a_read_only_role(api, monkeypatch):
    """Only the feedback operation has the mark."""
    assert [op.name for op in all_operations() if op.read_only_allowed] == ["feedback.record"]
    monkeypatch.setattr(REGISTRY["clock.set"], "read_only_allowed", True)
    error = api.post("/clock", {"clear": True}, user=EXAMINER).json()["error"]
    assert error["code"] == "role"
    assert READ_ONLY_TEXT not in error["message"]  # the role list of the operation refuses, as before
