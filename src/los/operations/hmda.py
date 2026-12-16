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
    `source_unavailable`, `edits_pending`, `checks_failed`, or `checked` for the named local checks only. An
    unsupported year or unavailable source returns empty content and zero lines. This is not platform validation or a
    submission. 422 `invalid_fact` for a text that is not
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


@operation(
    "hmda.record_year_scope",
    "POST",
    "/reports/hmda-year-scope",
    summary="Record synthetic HMDA institution-year scope",
    roles=("compliance",),
    body={"institution_id": "Id", "year": "Year", "reporter": "Code", "fixture_evidence": "Text"},
)
def record_year_scope(call: Call) -> dict:
    """Record an authorized synthetic attestation, not a verified legal eligibility determination."""
    from los.db.connection import transaction
    from los.errors import FactError, WorkflowError

    institution, year = call.body["institution_id"], call.body["year"]
    reporter, evidence = call.body["reporter"], call.body["fixture_evidence"].strip()
    if not 1900 <= year <= 9998 or reporter not in ("reporter", "nonreporter", "unknown") or not evidence:
        raise FactError("A valid year, fixture evidence and reporter state are required.")
    if not call.rt.conn.execute("SELECT 1 FROM originating_institution WHERE id=?", (institution,)).fetchone():
        raise NotFound("The institution is not known.")
    if reporter == "reporter":
        from los.suite_data import read_los_policy_adoption

        scope = read_los_policy_adoption(
            call.rt.conn,
            "lender.d13.reporter_scope",
            call.rt.clock.today(),
            unit="none",
            selector="event_date",
            value_type="text",
        )
        if scope.status != "before_adoption" and not (
            scope.status == "active"
            and scope.selected is not None
            and scope.selected.value
            == "fictional closed-end supported year and entity; no voluntary low-volume reporting"
        ):
            raise WorkflowError("The dated synthetic HMDA reporter scope needs review.")
    with transaction(call.rt.conn):
        old = call.rt.conn.execute(
            "SELECT * FROM hmda_year_scope WHERE institution_id=? AND reporting_year=?", (institution, year)
        ).fetchone()
        if old and (old["reporter"], old["evidence"]) != (reporter, evidence):
            raise WorkflowError("Different scope evidence is already recorded.")
        if not old:
            call.rt.conn.execute(
                "INSERT INTO hmda_year_scope VALUES (?, ?, ?, ?, ?, ?)",
                (institution, year, reporter, evidence, call.rt.clock.now().isoformat(), call.user["user_id"]),
            )
    return {"institution_id": institution, "year": year, "reporter": reporter, "synthetic": True}


@operation(
    "hmda.year_end",
    "GET",
    "/reports/hmda-year-end/{institution_id}/{year}",
    summary="Read the synthetic institution-year event and draft deadline",
    roles=("compliance", "examiner"),
)
def year_end(call: Call) -> dict:
    """Read the event and evidence for one institution-year. No filing is sent."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from los.clock import INSTITUTION_ZONE

    institution, year = call.path["institution_id"], call.path["year"]
    if len(year) != 4 or not year.isdigit():
        raise BadRequest("Send a four-digit reporting year.")
    args = (institution, int(year))
    scope = call.rt.conn.execute(
        "SELECT * FROM hmda_year_scope WHERE institution_id=? AND reporting_year=?", args
    ).fetchone()
    event = call.rt.conn.execute(
        "SELECT * FROM hmda_year_event WHERE institution_id=? AND reporting_year=?", args
    ).fetchone()
    proof = call.rt.conn.execute(
        "SELECT * FROM hmda_year_submission WHERE institution_id=? AND reporting_year=?", args
    ).fetchone()
    status = None
    if event:
        if proof:
            day = (
                datetime.fromisoformat(proof["submitted_at"]).astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat()
            )
            status = "attested_timely" if day <= event["due_date"] else "attested_late"
        else:
            status = "missed" if call.rt.clock.today().isoformat() > event["due_date"] else "open"
    return {
        "scope": dict(scope) if scope else None,
        "event": dict(event) if event else None,
        "submission": dict(proof) if proof else None,
        "deadline_status": status,
        "scope_evidence": "attested_synthetic" if scope else "missing",
        "submission_evidence": "attested_unverified" if proof else "missing",
        "draft": True,
    }


@operation(
    "hmda.record_year_submission",
    "POST",
    "/reports/hmda-year-end/{institution_id}/{year}/external-submission",
    summary="Record institution-year external submission evidence",
    roles=("compliance",),
    body={
        "submitted_at": "Text",
        "issuing_agency": "Text",
        "acknowledgment": "Text",
        "certifier": "Text",
        "supporting_document": "Text",
    },
)
def record_year_submission(call: Call) -> dict:
    """Record an authorized submission attestation. This does not verify or send a filing."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from los.clock import INSTITUTION_ZONE
    from los.db.connection import transaction
    from los.errors import FactError, WorkflowError

    institution, year = call.path["institution_id"], call.path["year"]
    if len(year) != 4 or not year.isdigit():
        raise FactError("A valid reporting year is required.")
    try:
        submitted = datetime.fromisoformat(call.body["submitted_at"].replace("Z", "+00:00"))
    except ValueError:
        raise FactError("A submission time with an offset is required.") from None
    if (
        submitted.tzinfo is None
        or submitted.utcoffset() is None
        or submitted > call.rt.clock.now()
        or submitted.astimezone(ZoneInfo(INSTITUTION_ZONE)).year <= int(year)
    ):
        raise FactError("Submission must follow the reporting year and cannot be in the future.")
    names = ("issuing_agency", "acknowledgment", "certifier", "supporting_document")
    values = (submitted.isoformat(), *(call.body[name].strip() for name in names))
    if any(not value for value in values):
        raise FactError("Complete submission evidence is required.")
    args = (institution, int(year))
    with transaction(call.rt.conn):
        if not call.rt.conn.execute(
            "SELECT 1 FROM hmda_year_event WHERE institution_id=? AND reporting_year=?", args
        ).fetchone():
            raise WorkflowError("The institution-year event is not established.")
        old = call.rt.conn.execute(
            "SELECT * FROM hmda_year_submission WHERE institution_id=? AND reporting_year=?", args
        ).fetchone()
        if old and tuple(old[name] for name in ("submitted_at", *names)) != values:
            raise WorkflowError("Different submission evidence is already recorded.")
        if not old:
            call.rt.conn.execute(
                "INSERT INTO hmda_year_submission VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (*args, *values, call.rt.clock.now().isoformat(), call.user["user_id"]),
            )
    return year_end(call)
