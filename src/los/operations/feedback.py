"""Feedback operations: a tester writes about a page, and the staff who run the pilot read it."""

from __future__ import annotations

import json

from los.operations.registry import Call, operation
from los.services.feedback import TEXTS, record_feedback


@operation(
    "feedback.record",
    "POST",
    "/feedback",
    summary="Record the feedback of a tester about a page",
    roles=(
        "loan_officer",
        "customer_service_rep",
        "underwriter",
        "approver",
        "appraiser",
        "closer",
        "funding_authorizer",
        "funding_releaser",
        "compliance",
        "examiner",
        "administrator",
    ),
    body={"kind": "Code", "page": "Text", "did": "Text?", "expected": "Text?", "happened": "Text?"},
)
def record(call: Call) -> dict:
    """Result: `{"feedback_id": number}`. Each role can call it, also a role that only reads. It changes no data of
    a loan.

    `kind` is `problem`, `not clear` or `idea`. `page` is the address of the page, from its first `/`. Write one or
    more of `did`, `expected` and `happened`. Do not send the personal data of a real person. 422 `invalid_fact`
    for a value that is not valid."""
    texts = {name: call.body.get(name, "") for name in TEXTS}
    user = call.user
    return {
        "feedback_id": record_feedback(
            call.rt, user["user_id"], user["roles"], call.body["kind"], call.body["page"], texts
        )
    }


@operation(
    "feedback.list",
    "GET",
    "/feedback",
    summary="List the feedback of the testers",
    roles=("administrator", "compliance"),
)
def list_feedback(call: Call) -> dict:
    """Result: `{"items": [{"feedback_id", "recorded_at", "demo_at", "user_id", "user_name", "roles": [text],
    "role_labels": [text], "page", "application_id", "application_number", "kind", "did", "expected",
    "happened"}]}`, the newest first. `application_id` and `application_number` are null when the page has none."""
    # read model
    labels = {row["role"]: row["label"] for row in call.rt.conn.execute("SELECT role, label FROM app_role")}
    names = {
        row["user_id"]: row["display_name"]
        for row in call.rt.conn.execute("SELECT user_id, display_name FROM app_user")
    }
    items = []
    for row in call.rt.conn.execute("SELECT * FROM feedback ORDER BY feedback_id DESC").fetchall():
        item = dict(row)
        item["roles"] = json.loads(item["roles"])
        item["role_labels"] = [labels.get(role, role) for role in item["roles"]]
        item["user_name"] = names.get(item["user_id"])
        number = None
        if item["application_id"]:
            fact = call.rt.store.current("application", item["application_id"]).get("application_number")
            number = fact.value if fact else None
        item["application_number"] = number
        items.append(item)
    return {"items": items}
