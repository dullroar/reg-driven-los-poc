"""A13 test-first contract draft; endpoint and response names remain subject to bridge agreement."""

from copy import deepcopy
from decimal import Decimal

import pytest

from tests.api.test_applications import add_request
from tests.api.test_decisions import APP, OFFICER, PARTY, set_fact


@pytest.fixture
def shared_closing_group_inputs(api, db_path):
    # The third request intentionally remains separate despite sharing an application.
    first, second, separate = [add_request(api, APP) for _ in range(3)]
    for request_id, amount in ((first, "100000.00"), (second, "300000.00"), (separate, "200000.00")):
        set_fact(db_path, "credit_request", request_id, "requested_amount", amount)
    payload = {
        "borrower_party_id": PARTY,
        "closing_date": "2027-06-01",
        "closing_evidence": "common-scheduled-closing-1",
        "members": [
            {"credit_request_id": first, "stock_requirement": "required", "stock_evidence": "stock-required-for-first"},
            {
                "credit_request_id": second,
                "stock_requirement": "required",
                "stock_evidence": "stock-required-for-second",
            },
        ],
        "costs": [
            {
                "kind": "stock",
                "amount": "1000.00",
                "description": "new shared stock",
                "source_reference": "stock-purchase-1",
            },
            {
                "kind": "origination",
                "amount": "500.00",
                "description": "shared origination charge",
                "source_reference": "charge-1",
                "paid_by": "applicant",
                "paid_to_category": "creditor",
                "one_time_loan_making_charge": True,
            },
        ],
    }
    return first, second, separate, payload


@pytest.mark.operation("closing_groups.record", "closing_groups.get")
def test_shared_closing_group_records_scoped_conserving_principal_shares(api, shared_closing_group_inputs):
    first, second, separate, payload = shared_closing_group_inputs
    response = api.post(f"/applications/{APP}/closing-groups", payload, OFFICER)
    assert response.status_code == 200, response.text
    group_id = response.json()["group_id"]
    read = api.get(f"/applications/{APP}/closing-groups/{group_id}", OFFICER)
    assert read.status_code == 200, read.text
    group = read.json()
    assert group["borrower_party_id"] == PARTY
    assert group["closing_date"] == "2027-06-01"
    assert group["status"] == "planned"  # no post-closing fact has been asserted
    assert group["policy_method"] == "pro_rata_by_principal" and group["policy_version_id"]
    assert {m["credit_request_id"] for m in group["members"]} == {first, second}
    assert separate not in {m["credit_request_id"] for m in group["members"]}
    by_kind = {c["kind"]: c for c in group["costs"]}
    for kind, total, first_share, second_share in (
        ("stock", "1000.00", "250.00", "750.00"),
        ("origination", "500.00", "125.00", "375.00"),
    ):
        cost = by_kind[kind]
        assert cost["cost_id"] and Decimal(cost["amount"]) == Decimal(total)
        shares = {s["credit_request_id"]: Decimal(s["amount"]) for s in cost["shares"]}
        assert shares == {first: Decimal(first_share), second: Decimal(second_share)}
        assert sum(shares.values()) == Decimal(total)


@pytest.mark.operation("closing_groups.record", "closing_groups.list")
@pytest.mark.parametrize(
    "variant", ["does_not_reconcile", "unknown_member", "missing_stock_evidence", "third_party_fee"]
)
def test_shared_closing_group_rejects_invalid_scope_atomically(api, shared_closing_group_inputs, variant):
    first, second, _, original = shared_closing_group_inputs
    payload = deepcopy(original)
    if variant == "does_not_reconcile":
        payload["costs"][1]["shares"] = {first: "125.00", second: "374.99"}
    elif variant == "unknown_member":
        payload["members"][1]["credit_request_id"] = "not-a-credit-request"
    elif variant == "missing_stock_evidence":
        payload["members"][1]["stock_evidence"] = ""
    else:
        payload["costs"][1]["paid_to_category"] = "third_party"
    response = api.post(f"/applications/{APP}/closing-groups", payload, OFFICER)
    assert response.status_code == 422, response.text
    # The read/list endpoint should show that a refused submission did not leave any partial group.
    groups = api.get(f"/applications/{APP}/closing-groups", OFFICER)
    assert groups.status_code == 200 and groups.json()["items"] == []


@pytest.mark.operation("closing_groups.record")
def test_shared_closing_group_principal_change_reports_unresolved(api, db_path, shared_closing_group_inputs):
    from los.runtime import close_runtime
    from tests.api.test_decisions import runtime

    first, _, separate, payload = shared_closing_group_inputs
    response = api.post(f"/applications/{APP}/closing-groups", payload, OFFICER)
    assert response.status_code == 200, response.text
    from los.services.closing_groups import group_cost_shares

    rt = runtime(db_path)
    try:
        scoped = group_cost_shares(rt, first)
        assert scoped.status == "resolved"
        assert {item.kind: item.amount for item in scoped.shares} == {
            "stock": Decimal("250.00"),
            "origination": Decimal("125.00"),
        }
        assert group_cost_shares(rt, separate).status == "not_grouped"
    finally:
        close_runtime(rt)
    set_fact(db_path, "credit_request", first, "requested_amount", "150000.00")
    rt = runtime(db_path)
    try:
        assert group_cost_shares(rt, first).status == "review"
    finally:
        close_runtime(rt)


@pytest.mark.operation("closing_groups.record", "closing_groups.get")
def test_shared_closing_group_excludes_documented_nonrequired_stock(api, shared_closing_group_inputs):
    first, second, _, payload = shared_closing_group_inputs
    payload["members"][1].update(stock_requirement="not_required", stock_evidence="no-stock-required-for-second")
    result = api.post(f"/applications/{APP}/closing-groups", payload, OFFICER)
    assert result.status_code == 200, result.text
    group = api.get(f"/applications/{APP}/closing-groups/{result.json()['group_id']}", OFFICER).json()
    stock = next(c for c in group["costs"] if c["kind"] == "stock")
    shares = {s["credit_request_id"]: Decimal(s["amount"]) for s in stock["shares"]}
    assert shares.get(first) == Decimal("1000.00") and shares.get(second, Decimal(0)) == 0


@pytest.mark.operation("closing_groups.record", "closing_groups.get")
def test_shared_closing_group_replaces_stale_revision_without_losing_history(api, db_path, shared_closing_group_inputs):
    first, second, _, payload = shared_closing_group_inputs
    original = api.post(f"/applications/{APP}/closing-groups", payload, OFFICER)
    assert original.status_code == 200, original.text
    old_id = original.json()["group_id"]
    set_fact(db_path, "credit_request", first, "requested_amount", "300000.00")
    # A complete replacement recalculates from the new captured fact and retains the old revision.
    replacement = api.post(f"/applications/{APP}/closing-groups", {**payload, "replaces_group_id": old_id}, OFFICER)
    assert replacement.status_code == 200, replacement.text
    new_id = replacement.json()["group_id"]
    assert new_id != old_id
    old = api.get(f"/applications/{APP}/closing-groups/{old_id}", OFFICER).json()
    new = api.get(f"/applications/{APP}/closing-groups/{new_id}", OFFICER).json()
    assert old["replaced_by_group_id"] == new_id and new["replaces_group_id"] == old_id
    stock = next(c for c in new["costs"] if c["kind"] == "stock")
    shares = {x["credit_request_id"]: Decimal(x["amount"]) for x in stock["shares"]}
    assert shares == {first: Decimal("500.00"), second: Decimal("500.00")}
    replay = api.post(f"/applications/{APP}/closing-groups", {**payload, "replaces_group_id": old_id}, OFFICER)
    assert replay.status_code in (409, 422)


@pytest.mark.operation("closing_groups.record")
def test_shared_closing_group_refuses_a_nonborrower_and_duplicate_members(api, shared_closing_group_inputs):
    _, _, _, payload = shared_closing_group_inputs
    wrong = {**payload, "borrower_party_id": "not-the-borrower"}
    assert api.post(f"/applications/{APP}/closing-groups", wrong, OFFICER).status_code == 422
    duplicate = deepcopy(payload)
    duplicate["members"][1] = dict(duplicate["members"][0])
    assert api.post(f"/applications/{APP}/closing-groups", duplicate, OFFICER).status_code == 422


@pytest.mark.operation("closing_groups.record")
def test_shared_closing_group_rejects_unknown_stock_requirement(api, shared_closing_group_inputs):
    _, _, _, payload = shared_closing_group_inputs
    payload["members"][1].update(stock_requirement="unknown", stock_evidence="requirement-pending")
    result = api.post(f"/applications/{APP}/closing-groups", payload, OFFICER)
    assert result.status_code == 422, result.text


@pytest.mark.operation("closing_groups.record", "closing_groups.get")
def test_shared_closing_group_largest_remainders_conserve_cents(api, shared_closing_group_inputs):
    first, second, _, payload = shared_closing_group_inputs
    payload["costs"] = [dict(payload["costs"][1], amount="0.03")]
    result = api.post(f"/applications/{APP}/closing-groups", payload, OFFICER)
    assert result.status_code == 200, result.text
    group = api.get(f"/applications/{APP}/closing-groups/{result.json()['group_id']}", OFFICER).json()
    shares = {s["credit_request_id"]: Decimal(s["amount"]) for s in group["costs"][0]["shares"]}
    assert shares == {first: Decimal("0.01"), second: Decimal("0.02")}
    assert sum(shares.values()) == Decimal("0.03")


@pytest.mark.operation("closing_groups.record")
def test_shared_closing_group_cannot_assert_actual_without_scoped_document(api, shared_closing_group_inputs):
    _, _, _, payload = shared_closing_group_inputs
    payload.update(status="actual", closing_date="2027-03-01", actual_document_id="unlinked-document")
    response = api.post(f"/applications/{APP}/closing-groups", payload, OFFICER)
    assert response.status_code == 422, response.text


@pytest.mark.operation("closing_groups.record", "closing_groups.get", "closing_groups.list")
def test_shared_closing_group_roles_limit_writes_and_allow_reads(api, shared_closing_group_inputs, user_with):
    _, _, _, payload = shared_closing_group_inputs
    path = f"/applications/{APP}/closing-groups"
    denied = api.post(path, payload, user_with("customer_service_rep"))
    assert denied.status_code == 403, denied.text
    denied = api.post(path, payload, user_with("examiner"))
    assert denied.status_code == 403, denied.text
    made = api.post(path, payload, user_with("compliance"))
    assert made.status_code == 200, made.text
    group_id = made.json()["group_id"]
    for role in ("loan_officer", "customer_service_rep", "compliance", "examiner"):
        user = user_with(role)
        assert api.get(path, user).status_code == 200
        assert api.get(f"{path}/{group_id}", user).status_code == 200
