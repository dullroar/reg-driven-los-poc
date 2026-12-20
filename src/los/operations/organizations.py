"""Select an explicit originating institution and office."""

from los.operations.applications import _application
from los.operations.registry import Call, operation
from los.services import organizations


@operation("organizations.list", "GET", "/organizations", summary="List originating institutions and offices")
def list_organizations(call: Call) -> dict:
    """List named offices and their parent institutions."""
    items = []
    for row in call.rt.conn.execute("SELECT id, originating_institution_id FROM originating_office ORDER BY rowid"):
        office, institution = row[0], row[1]
        if organizations.valid_pair(call.rt, institution, office):
            items.append(
                {
                    "institution_id": institution,
                    "office_id": office,
                    "institution_name": call.rt.store.get("originating_institution", institution, "name").value,
                    "office_name": call.rt.store.get("originating_office", office, "name").value,
                }
            )
    return {"items": items}


@operation(
    "organizations.assign",
    "POST",
    "/applications/{application_id}/organization",
    summary="Record the originating institution and office",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"originating_institution_id": "Id", "originating_office_id": "Id", "change_reason": "Text?"},
)
def assign(call: Call) -> dict:
    """Record the paired institution and office with authenticated staff provenance."""
    app = _application(call)
    organizations.assign(
        call.rt,
        app,
        call.body["originating_institution_id"],
        call.body["originating_office_id"],
        by=call.user["user_id"],
        change_reason=call.body.get("change_reason"),
    )
    return {"application_id": app, "ok": True}
