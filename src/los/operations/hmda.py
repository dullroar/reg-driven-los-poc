"""HMDA operations: the register of a quarter, the documented exclusions and the lock (gate G-08).

Part I section E, requirements 080 and 081. The rows hold monitoring values, so the roles of the user go to the
builder, which refuses a user without the role compliance.
"""

from __future__ import annotations

import json
from typing import Any

from los import monitoring
from los.operations.registry import BadRequest, Call, GateBlocked, NotFound, operation
from los.reports import hmda, hmda_completion
from los.workflow.gates.g08 import lock_quarter, register_lock_gate


def _stored(call: Call, quarter: str) -> list[Any]:
    # read model
    return call.rt.conn.execute(
        'SELECT credit_request_id, "row", validated, problems FROM hmda_register_row WHERE quarter = ?'
        " ORDER BY credit_request_id",
        (quarter,),
    ).fetchall()


@operation(
    "hmda.quarters",
    "GET",
    "/reports/hmda-quarters",
    summary="List the quarters of each year that has register rows",
    roles=("compliance", "examiner"),
)
def hmda_quarters(call: Call) -> dict:
    """Result: `{"items": [{"year", "quarter", "locked": bool, "row_count"}]}`. A year with one row or more has an
    item for each of its four quarters, because the register file of a year needs the four."""
    return {"items": hmda.quarters_with_rows(call.rt)}


@operation(
    "hmda.lar_file",
    "GET",
    "/reports/hmda-file/{year}",
    summary="Make the register file of a year in the layout of the filing guide",
    roles=("compliance", "examiner"),
)
def hmda_lar_file(call: Call) -> dict:
    """Result: `{"year", "draft": bool, "locked": bool, "redacted": bool, "guide", "filing_review",
    "file_name", "content", "line_count", "gaps": [{"record", "field_number", "name", "requirement", "deferred": bool,
    "reason"}], "validation": {"ran": [edit name], "findings": [{"edit", "line", "fields", "reason"}],
    "not_run": [{"edit", "reason"}]}}`. A finding gives one-based line and field numbers; line 0 refers to the whole
    file. `content` is pipe-delimited with the transmittal first. An open quarter requires `draft=true` (409 otherwise).
    An open snapshot, withheld values, gaps, failed checks or unrun published syntactical or validity edits keep the
    output draft. `locked` and `redacted` are separate from review. `filing_review` is `unsupported_year`,
    `edits_pending`, `checks_failed`, or `checked` for the named local checks only. An unsupported year returns empty
    content and zero lines. This is not platform validation or a submission. 422 `invalid_fact` for a text that is not
    a year. A user without the role compliance gets no monitoring value, and cannot make a draft of an open quarter
    with rows (403, on the access log)."""
    return hmda.lar_file(
        call.rt,
        call.path["year"],
        by=call.user["user_id"],
        user_roles=call.user["roles"],
        draft=call.query.get("draft") == "true",
    )


@operation(
    "hmda.exclusions",
    "GET",
    "/reports/hmda-exclusions",
    summary="List documented HMDA exclusions",
    roles=("compliance", "examiner"),
)
def exclusions(call: Call) -> dict:
    """Return all documented exclusions. The records do not store a quarter or a lock snapshot."""
    rows = call.rt.conn.execute(
        "SELECT credit_request_id, reason, documented_by FROM hmda_exclusion ORDER BY credit_request_id"
    ).fetchall()
    return {"items": [dict(row) for row in rows]}


@operation(
    "hmda.quarter",
    "GET",
    "/reports/hmda/{quarter}",
    summary="Read the register rows of a quarter",
    roles=("compliance", "examiner"),
)
def hmda_quarter(call: Call) -> dict:
    """Result: `{"quarter", "locked": bool, "rows": [register row], "problems": [{"credit_request_id",
    "problems": [text]}]}`. An open quarter shows a preview. A locked quarter shows the stored
    rows are returned. 422 `invalid_fact` for a text that is not a quarter such as `2027Q1`. A user without the role
    compliance gets no monitoring values: the rows of a locked quarter come without them, and the preview of an open
    quarter is refused (403, on the access log)."""
    quarter = call.path["quarter"]
    locked = hmda.is_locked(call.rt, quarter)
    if locked:
        hmda.quarter_bounds(quarter)
        rows = [json.loads(item["row"]) for item in _stored(call, quarter)]
        if monitoring.READ_ROLE not in call.user["roles"]:
            rows = [{key: value for key, value in row.items() if key != "monitoring"} for row in rows]
    else:
        preview = hmda.preview_quarter(call.rt, quarter, by=call.user["user_id"], user_roles=call.user["roles"])
        return {
            "quarter": quarter,
            "locked": False,
            "rows": [row for row, _ in preview],
            "problems": [
                {"credit_request_id": row["credit_request_id"], "problems": problems}
                for row, problems in preview
                if problems
            ],
        }
    problems = [
        {"credit_request_id": item["credit_request_id"], "problems": json.loads(item["problems"])}
        for item in _stored(call, quarter)
        if not item["validated"]
    ]
    return {"quarter": quarter, "locked": locked, "rows": rows, "problems": problems}


@operation(
    "hmda.build",
    "POST",
    "/reports/hmda/{quarter}/build",
    summary="Store the register rows of an open quarter",
    roles=("compliance",),
    body={},
)
def build_register(call: Call) -> dict:
    quarter = call.path["quarter"]
    rows = hmda.build_quarter(call.rt, quarter, by=call.user["user_id"], user_roles=call.user["roles"])
    return {"quarter": quarter, "row_count": len(rows)}


@operation(
    "hmda.document_exclusion",
    "POST",
    "/reports/hmda/{quarter}/exclusions",
    summary="Document why a credit request is not on the register",
    roles=("compliance",),
    body={"credit_request_id": "Id", "reason": "Text"},
)
def document_exclusion(call: Call) -> dict:
    """Result: `{"ok": true, "credit_request_id"}`. 404 for an unknown credit request. 403 `control` for an empty
    reason."""
    credit_request_id = call.body["credit_request_id"]
    # read model
    if call.rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone() is None:
        raise NotFound(f"there is no credit request {credit_request_id}")
    hmda.document_exclusion(call.rt, credit_request_id, call.body["reason"], by=call.user["user_id"])
    return {"ok": True, "credit_request_id": credit_request_id}


@operation(
    "hmda.lock",
    "POST",
    "/reports/hmda/{quarter}/lock",
    summary="Lock the register of a quarter (gate G-08)",
    roles=("compliance",),
    body={},
)
def hmda_lock(call: Call) -> dict:
    """Result: `{"ok": true, "quarter", "locked": true}`. 409 `gate_blocked` gives the reasons G-08 refuses a lock.

    `G08_ACTION_STATE_CONFLICT` names an application whose recorded final action disagrees with its workflow status.
    `G08_ACTION_UNVERIFIED` names unresolved final action evidence. `AR-08_MISSING` names the application and credit
    request and directs the caller to run determinations. A consistent reportable action still needs a valid current
    register row or a documented exclusion. `G08_LINEAGE_MISSING` directs the caller to rebuild an open register row
    without captured evidence. An invalid quarter or a quarter that is locked already is refused.
    """
    quarter = call.path["quarter"]
    if not quarter:
        raise BadRequest("send a quarter")
    result = register_lock_gate(call.rt, "", quarter=quarter)
    if not result.passed:
        raise GateBlocked(result)
    lock_quarter(call.rt, quarter, by=call.user["user_id"])
    return {"ok": True, "quarter": quarter, "locked": True}


@operation(
    "hmda.record_row_evidence",
    "POST",
    "/reports/hmda/{quarter}/recorded-rows",
    summary="Record evidence of a stored register row",
    roles=("compliance",),
    body={"credit_request_id": "Id"},
)
def record_row_evidence(call: Call) -> dict:
    """Retain the stored row and its lineage as evidence for the exact final action occurrence."""
    return hmda_completion.record_row(
        call.rt, call.path["quarter"], call.body["credit_request_id"], by=call.user["user_id"]
    )


@operation(
    "hmda.record_external_submission",
    "POST",
    "/reports/hmda/{year}/external-submission",
    summary="Record an externally submitted annual register",
    roles=("compliance",),
    body={
        "submitted_at": "Text",
        "issuing_agency": "Text",
        "acknowledgment": "Text",
        "certifier": "Text",
        "supporting_document": "Text",
    },
)
def record_external_submission(call: Call) -> dict:
    """Record evidence of an existing external submission; this operation sends no filing."""
    return hmda_completion.record_submission(call.rt, call.path["year"], call.body, by=call.user["user_id"])


@operation(
    "hmda.external_submission",
    "GET",
    "/reports/hmda/{year}/external-submission",
    summary="Read recorded evidence of an external annual submission",
    roles=("compliance", "examiner"),
)
def external_submission(call: Call) -> dict:
    """Return existing institution-year evidence; no register monitoring information is exposed."""
    year = call.path["year"]
    if len(year) != 4 or not year.isdigit():
        raise BadRequest("Send a four-digit reporting year.")
    row = call.rt.conn.execute("SELECT * FROM hmda_external_submission WHERE reporting_year=?", (int(year),)).fetchone()
    return {"year": int(year), "submission": dict(row) if row else None}
