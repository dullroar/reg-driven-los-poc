"""Record and read planned EIR closing groups."""

from los.operations.closing import require_application
from los.operations.registry import Call, NotFound, operation
from los.services import closing_groups


@operation(
    "closing_groups.record",
    "POST",
    "/applications/{application_id}/closing-groups",
    summary="Record a planned closing group and its allocated costs",
    roles=("loan_officer", "compliance"),
    body={
        "borrower_party_id": "Id",
        "closing_date": "Date",
        "closing_evidence": "Text",
        "members": "List",
        "costs": "List",
        "replaces_group_id": "Id?",
        "status": "Text?",
        "actual_document_id": "Id?",
    },
)
def record(call: Call) -> dict:
    """Record planned, same-application group evidence and reconciled shares.

    Result: `{"group_id": id}`. Uses authenticated actor and current policy and principal versions.
    404 if the application is unknown; 422 if scope, evidence, eligible costs or shares are invalid.
    Actual co-closing is not certified by this operation.
    """
    aid = call.path["application_id"]
    require_application(call, aid)
    group_id = closing_groups.record_group(call.rt, aid, **call.body, by=call.user["user_id"])
    return {"group_id": group_id}


@operation(
    "closing_groups.list",
    "GET",
    "/applications/{application_id}/closing-groups",
    summary="List planned closing group revisions",
    roles=("loan_officer", "customer_service_rep", "compliance", "examiner"),
)
def list_groups(call: Call) -> dict:
    """Result: `{"items": [group]}` with immutable group revisions. 404 if application is unknown."""
    aid = call.path["application_id"]
    require_application(call, aid)
    rows = call.rt.conn.execute(
        "SELECT group_id FROM eir_closing_group WHERE application_id = ? ORDER BY recorded_at, group_id", (aid,)
    )
    return {"items": [closing_groups.group_details(call.rt, aid, row["group_id"]) for row in rows]}


@operation(
    "closing_groups.get",
    "GET",
    "/applications/{application_id}/closing-groups/{group_id}",
    summary="Read one planned closing group revision",
    roles=("loan_officer", "customer_service_rep", "compliance", "examiner"),
)
def get_group(call: Call) -> dict:
    """Result: group with recorded evidence, policy and principal versions, shares and replacement IDs.

    404 if the group or application is unknown.
    """
    aid = call.path["application_id"]
    require_application(call, aid)
    result = closing_groups.group_details(call.rt, aid, call.path["group_id"])
    if result is None:
        raise NotFound("No such closing group belongs to this application.")
    return result
