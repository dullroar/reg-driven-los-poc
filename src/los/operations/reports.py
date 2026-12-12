"""Report operations: the catalog of reports, young, beginning and small farmers, overrides, lineage, retention,
board, batch control.

Specification Part II sections 9, 10 (IC-4 to IC-6) and 12. Each operation reads the call and calls one report
function. The catalog gives the rows of `regulatory_reports.csv`. The retention report deletes nothing.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from los import retention
from los.errors import ControlError
from los.operations.registry import BadRequest, Call, NotFound, operation
from los.reports import board, classification, interfaces, lineage, regimes, ybs
from los.services.classification import record_classifications


def _day(call: Call, name: str) -> date:
    text = call.query.get(name, "")
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise BadRequest(f"send the query {name} as a date such as 2027-01-31", {name: "required"}) from None


def _period(call: Call) -> tuple[date, date]:
    start, end = _day(call, "period_start"), _day(call, "period_end")
    if end < start:
        raise BadRequest("period_end is before period_start", {"period_end": "before period_start"})
    return start, end


@operation("reports.catalog", "GET", "/reports/catalog", summary="List the reports of each regime and their receivers")
def report_catalog(call: Call) -> dict:
    """Result: `{"items": [{"regime_id", "regime_label", "report", "receiver", "when_due", "citation", "built",
    "where"}]}`, in the order of `regulatory_reports.csv`. There is one item for each regime, then the items that
    belong to no regime (`regime_id` and `regime_label` are empty). `built` is `yes`, `in part` or `no`. `where`
    is the address of a page, or the reason why the product does not make the report. `to verify` means that the
    specification does not say. The operation changes nothing."""
    labels = {item.regime_id: item.label for item in regimes.load_regimes(call.rt.reference_dir)}
    path = Path(call.rt.reference_dir) / "regulatory_reports.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return {"items": [{**row, "regime_label": labels.get(row["regime_id"], "")} for row in rows]}


@operation(
    "reports.classification",
    "GET",
    "/reports/classification",
    summary="Report original booked principal by activity",
    roles=("loan_officer", "underwriter", "approver", "closer", "compliance", "examiner"),
)
def classification_report(call: Call) -> dict:
    """Result: `{"classes", "unclassified", "total", "missing_principal", "reconciled"}`.

    The original booked amount and activity evidence come from each loan's immutable snapshot. Missing principal
    is listed by loan ID and makes reconciliation false. This is not current exposure or a regulatory Call Report.
    """
    return classification.classification_report(call.rt)


@operation(
    "classification.record",
    "POST",
    "/credit-requests/{credit_request_id}/classifications",
    summary="Record dated local classifications",
    roles=("loan_officer", "underwriter"),
    body={"classifications": "Object", "change_reason": "Text?"},
)
def record_classification(call: Call) -> dict:
    """Record local codes with a source and effective date for each classification. Returns request ID and ok."""
    request_id = call.path["credit_request_id"]
    if call.rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ?", (request_id,)).fetchone() is None:
        raise NotFound(f"there is no credit request {request_id}")
    return record_classifications(
        call.rt,
        request_id,
        by=call.user["user_id"],
        classifications=call.body["classifications"],
        change_reason=call.body.get("change_reason"),
    )


@operation("reports.ybs", "GET", "/reports/ybs", summary="Report the young, beginning and small farmer loans")
def ybs_report(call: Call) -> dict:
    """Query: `period_start` and `period_end` (dates, both days count). Result: `{"period_start", "period_end",
    "loans", "amount", <flag>: {"count", "amount"}, "any_flag", "no_flag", "unflagged": [loan ID]}`. Money is
    text."""
    start, end = _period(call)
    return ybs.ybs_report(call.rt, start, end)


@operation(
    "reports.overrides",
    "GET",
    "/reports/overrides-and-exceptions",
    summary="List each override of a determination and each underwriting exception",
)
def overrides_report(call: Call) -> dict:
    """Query: `period_start` and `period_end`. Result: `{"items": [{"kind", "date", "subject", "details"}]}`, oldest
    first. `kind` is `determination_override` or `decision_exception`."""
    start, end = _period(call)
    items = board.overrides_and_exceptions(call.rt, start, end)
    return {"items": [item for item in items if item["kind"] != board.COMPENSATING_CONTROL]}


@operation(
    "reports.lineage",
    "GET",
    "/lineage/{determination_id}",
    summary="Trace a determination back to its facts, sources and documents",
)
def determination_lineage(call: Call) -> dict:
    """Result: `{"determination": {...}, "facts": [{"key", "fact_id", "value", "source", "collected_by",
    "collected_at", "verification_status", "supporting_document_id", "superseded_at"}], "parameters": [{"name",
    "version", "value", "effective_from", "approved_by"}], "earlier": [the same shape for each determination that
    this one read]}`. 404 for an unknown determination."""
    text = call.path["determination_id"]
    if not text.isdigit():
        raise NotFound(f"there is no determination {text}")
    # read model
    found = call.rt.conn.execute("SELECT 1 FROM determination WHERE determination_id = ?", (int(text),)).fetchone()
    if found is None:
        raise NotFound(f"there is no determination {text}")
    return lineage.lineage(call.rt, int(text))


@operation("reports.retention", "GET", "/reports/retention", summary="List the records that can be disposed of")
def retention_report(call: Call) -> dict:
    """Result: `{"items": [{"record_id", "kind", "application_id", "disposal_date", "classes"}]}` as of the clock
    date. The proof of concept deletes nothing."""
    return {"items": retention.disposal_report(call.rt, call.rt.clock.now().date())}


@operation("reports.board", "GET", "/reports/board", summary="Report to the board: overrides, exceptions, controls")
def board_report(call: Call) -> dict:
    """Query: `period_start` and `period_end`. Result: `{"items": [{"kind", "date", "subject", "details"}]}`, oldest
    first. `kind` is `determination_override`, `decision_exception` or `compensating_control`."""
    start, end = _period(call)
    return {"items": board.overrides_and_exceptions(call.rt, start, end)}


@operation(
    "reports.receive_batch",
    "POST",
    "/interfaces/batches/{batch_id}",
    summary="Receive an interface batch and check its count and control total",
    roles=("administrator",),
    body={"records": "List", "amount_field": "Text?"},
)
def receive_batch(call: Call) -> dict:
    """Body: `records` (a list of objects) and `amount_field` (default `amount`). Result: `{"batch_id", "name",
    "record_count", "control_total", "status"}` with status `accepted`. A count or a total that differs from the
    batch sets the status `held` and the answer is 403 `control`. 404 for an unknown batch. 403 `control` for a
    batch that is `accepted` or `held` already."""
    text = call.path["batch_id"]
    # read model
    if (
        not text.isdigit()
        or call.rt.conn.execute("SELECT 1 FROM interface_batch WHERE batch_id = ?", (int(text),)).fetchone() is None
    ):
        raise NotFound(f"there is no batch {text}")
    batch = interfaces.receive_batch(
        call.rt, int(text), call.body["records"], call.body.get("amount_field") or "amount"
    )
    if batch.status != "accepted":
        raise ControlError(
            f"The count or the control total of the records differs from batch {batch.batch_id}. It is held.",
            spec_ids=("IC-5",),
        )
    return {
        "batch_id": batch.batch_id,
        "name": batch.name,
        "record_count": batch.record_count,
        "control_total": batch.control_total,
        "status": batch.status,
    }
