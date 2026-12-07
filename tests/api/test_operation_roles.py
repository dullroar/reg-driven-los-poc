"""The roles of each operation (finding F-08; `plans/role-pilot/reference/role-matrix.md`)."""

import pytest

from los.db.connection import connect
from los.operations import all_operations

LO, CSR, CA, AP, APR, CL = (
    "loan_officer",
    "customer_service_rep",
    "underwriter",
    "approver",
    "appraiser",
    "closer",
)
FA, FR, CO, EX, AD = "funding_authorizer", "funding_releaser", "compliance", "examiner", "administrator"
STAFF = (LO, CSR, CA, AP, CL, FA, FR, CO, AD)

# Each `POST` operation and its roles, copied from the role matrix.
POST_ROLES = {
    **dict.fromkeys(
        (
            "applications.create",
            "applications.add_party",
            "applications.add_credit_request",
            "applications.add_collateral",
            "applications.intent_to_proceed",
            "applications.mark_incomplete",
            "applications.items_supplied",
            "applications.withdraw",
            "documents.request_verification",
            "parties.add_relationship",
            "valuations.order",
            "decisions.accept_counteroffer",
            "decisions.reject_counteroffer",
            "decisions.accept_commitment",
            "decisions.commitment_not_accepted",
        ),
        (LO, CSR),
    ),
    **dict.fromkeys(
        ("applications.price", "applications.mark_complete", "fees.charge", "deadlines.record_condition"), (LO,)
    ),
    **dict.fromkeys(
        (
            "documents.record",
            "notices.send",
            "notices.record_receipt",
            "decisions.send_notice",
            "decisions.record_notice_receipt",
            "monitoring.record",
            "reviews.request",
            "reviews.request_evaluation",
            "reviews.evaluator_list_sent",
            "reviews.evaluator_engaged",
        ),
        (LO, CSR, CO),
    ),
    **dict.fromkeys(
        (
            "determinations.run",
            "determinations.request_override",
            "tasks.close",
            "decisions.record_compensating_control",
        ),
        STAFF,
    ),
    **dict.fromkeys(("decisions.record", "underwriting.record_standards", "underwriting.add_exception"), (CA, AP)),
    **dict.fromkeys(("hmda.build", "hmda.document_exclusion", "hmda.lock"), (CO,)),
    **dict.fromkeys(("clock.set", "jobs.run_daily", "parameters.approve", "parameters.propose"), (AD,)),
    "reports.receive_batch": (AD,),
    "applications.add_child": (LO, CSR, CA),
    "facts.record": (LO, CSR, CA, CO),
    "valuations.complete": (APR, LO, CSR),
    "valuations.rely_on": (CA, AP),
    "decisions.confirm_reasons": (CA, AP, CO),
    "decisions.approve_compensating_control": (CO,),
    "determinations.approve_override": (AP, CO),
    "reviews.schedule_committee": (AP, CO),
    # Specification section 7.4 wins over the matrix: the committee decision is an act of the approver.
    "reviews.committee_decision": (AP,),
    "loans.book": (CL,),
    "closing.consummate": (CL,),
    "closing.record_executed_terms": (CL,),
    "disbursements.authorize": (FA,),
    "disbursements.change_payee": (FA,),
    "disbursements.release": (FR,),
}

# The `GET` operations that name roles. The examiner reads each one.
GET_ROLES = {
    "hmda.quarter": (CO, EX),
    "monitoring.access_log": (CO, EX),
    "underwriting.get": (CA, AP, EX),
}


def operations(method: str) -> dict:
    return {op.name: op for op in all_operations() if op.method == method}


def test_each_post_operation_names_a_role():
    assert [name for name, op in operations("POST").items() if not op.roles] == []


def test_the_roles_are_those_of_the_matrix():
    assert {name: set(op.roles) for name, op in operations("POST").items()} == {
        name: set(roles) for name, roles in POST_ROLES.items()
    }
    assert {name: set(op.roles) for name, op in operations("GET").items() if op.roles} == {
        name: set(roles) for name, roles in GET_ROLES.items()
    }


def test_the_examiner_can_call_no_post_operation(api):
    for name, op in operations("POST").items():
        assert EX not in op.roles, name
        assert not op.read_only_allowed, name
    refused = api.post("/loans/none/book", {}, "u-exam")
    assert (refused.status_code, refused.json()["error"]["code"]) == (403, "role")


def test_the_appraiser_changes_only_what_the_matrix_gives():
    assert [name for name, op in operations("POST").items() if APR in op.roles] == ["valuations.complete"]


@pytest.mark.operation("loans.book")
def test_a_user_with_another_role_is_refused(api):
    refused = api.post("/loans/none/book", {}, "u-officer")
    assert (refused.status_code, refused.json()["error"]["code"]) == (403, "role")


@pytest.mark.operation("applications.list", "users.list", "system.health", "catalog.entities")
def test_the_appraiser_reads_only_the_open_groups(api):
    for path in ("/users", "/health", "/catalog/entities"):
        assert api.get(path, "u-appraiser").status_code == 200, path
    for path in ("/applications", "/parties", "/applications/s01-app/events", "/spec"):
        refused = api.get(path, "u-appraiser")
        assert (refused.status_code, refused.json()["error"]["code"]) == (403, "role"), path


@pytest.mark.operation("monitoring.get")
@pytest.mark.spec("MI-2")
@pytest.mark.parametrize("user", ["u-exam", "u-appraiser"])
def test_a_refused_read_of_monitoring_values_is_logged(api, user):
    application_id = api.post("/applications", {"channel": "in_person"}, "u-officer").json()["application_id"]
    refused = api.get(f"/applications/{application_id}/monitoring", user, party_id="s01-party-1")
    assert refused.status_code == 403, refused.text
    conn = connect(api.db)
    try:
        sql = "SELECT allowed FROM access_log WHERE user_id = ?"
        assert [row["allowed"] for row in conn.execute(sql, (user,))] == [0]
    finally:
        conn.close()


@pytest.mark.operation("monitoring.access_log", "underwriting.get")
def test_the_examiner_reads_what_staff_reads(api):
    application_id = api.post("/applications", {"channel": "in_person"}, "u-officer").json()["application_id"]
    for path in ("", "/monitoring/access-log", "/underwriting"):
        response = api.get(f"/applications/{application_id}{path}", "u-exam")
        assert response.status_code == 200, response.text


def order(api, evaluator: str) -> str:
    response = api.post("/collateral/s01-col-1/valuations", {"evaluator_party_id": evaluator}, "u-officer")
    assert response.status_code == 200, response.text
    return response.json()["valuation_id"]


def complete(api, valuation_id: str, facts: dict, user: str):
    return api.post(f"/valuations/{valuation_id}/complete", {"facts": facts}, user)


@pytest.mark.operation("valuations.complete")
@pytest.mark.parametrize("kind", ["appraisal", "valuation"])
def test_only_the_appraiser_of_the_order_completes_an_appraisal(api, kind):
    facts = {"valuation_kind": kind, "value": "275000.00"}
    own = order(api, "inst-party-appraiser")
    other = order(api, "s01-party-1")
    for valuation_id, user in ((own, "u-officer"), (own, "u-csr"), (other, "u-appraiser")):
        refused = complete(api, valuation_id, facts, user)
        assert (refused.status_code, refused.json()["error"]["code"]) == (403, "control"), user
    moved = complete(api, own, {**facts, "evaluator_party_id": "s01-party-1"}, "u-appraiser")
    assert moved.status_code == 403
    done = complete(api, own, facts, "u-appraiser")
    assert done.status_code == 200, done.text
    # A change of the kind does not open a completed appraisal to another role.
    assert complete(api, own, {"valuation_kind": "avm"}, "u-officer").status_code == 403


@pytest.mark.operation("valuations.complete")
@pytest.mark.parametrize("kind", ["applicant_estimate", "purchase_price", "avm"])
def test_data_entry_roles_complete_the_other_kinds(api, kind):
    facts = {"valuation_kind": kind, "value": "275000.00"}
    valuation_id = order(api, "inst-party-appraiser")
    assert complete(api, valuation_id, facts, "u-appraiser").status_code == 403
    done = complete(api, valuation_id, facts, "u-csr")
    assert done.status_code == 200, done.text


@pytest.mark.operation("valuations.complete")
def test_a_valuation_with_no_kind_is_not_open_to_data_entry(api):
    refused = complete(api, order(api, "s01-party-1"), {"value": "275000.00"}, "u-officer")
    assert refused.status_code == 403


@pytest.mark.operation("facts.record")
@pytest.mark.parametrize("attribute", ["value", "valuation_kind", "completed_at", "evaluator_party_id"])
def test_facts_record_does_not_go_around_the_valuation_rule(api, attribute):
    valuation_id = order(api, "inst-party-appraiser")
    refused = api.post(
        f"/entities/valuation/{valuation_id}/facts",
        {"values": {attribute: "x"}, "source": "staff_observed"},
        "u-officer",
    )
    assert (refused.status_code, refused.json()["error"]["code"]) == (422, "invalid_fact")
