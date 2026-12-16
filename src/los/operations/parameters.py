"""Parameter operations: read the parameters and their history, change them with two users, list the delegations.

Specification Part II section 1 and control IC-7. Each operation reads the call and calls one `Params` function.
"""

from __future__ import annotations

from los.errors import FactError
from los.operations.registry import Call, NotFound, operation
from los.params import release_evidence

_VERSION_KEYS = (
    "parameter_version_id",
    "parameter",
    "scope",
    "value",
    "type",
    "unit",
    "effective_from",
    "effective_to",
    "mark",
    "source",
    "decision",
    "approved_by",
    "approved_at",
)


def _version(row) -> dict:
    return {key: row[key] for key in _VERSION_KEYS}


def _pending(call: Call, name: str | None = None) -> list[dict]:
    # read model
    sql = (
        "SELECT change_id, parameter, new_value, effective_from, proposed_by, proposed_at, approved_by, approved_at,"
        " source, status FROM parameter_change"
    )
    args: tuple = ()
    if name is not None:
        sql += " WHERE parameter = ?"
        args = (name,)
    rows = call.rt.conn.execute(sql + " ORDER BY proposed_at, change_id", args).fetchall()
    return [dict(row) for row in rows]


@operation("parameters.list", "GET", "/parameters", summary="List each parameter with the value in force today")
def list_parameters(call: Call) -> dict:
    """Result: `{"items": [{"parameter", "scope", "value", "type", "unit", "effective_from", "effective_to",
    "mark", "source", "decision", "parameter_version_id", "approved_by", "pending": [{"change_id", "new_value",
    "effective_from", "proposed_by", "proposed_at"}]}]}`. The value is the text of the version in force on the
    clock date. A parameter with no version in force on that date is not listed. `pending` holds the changes that
    wait for approval."""
    today = call.rt.clock.today().isoformat()
    # read model
    rows = call.rt.conn.execute(
        "SELECT * FROM parameter p WHERE p.effective_from <= ? AND (p.effective_to IS NULL OR p.effective_to >= ?)"
        " AND p.effective_from = (SELECT MAX(q.effective_from) FROM parameter q WHERE q.parameter = p.parameter"
        " AND q.effective_from <= ? AND (q.effective_to IS NULL OR q.effective_to >= ?))"
        " ORDER BY p.parameter",
        (today, today, today, today),
    ).fetchall()
    waiting: dict[str, list[dict]] = {}
    for change in _pending(call):
        if change["status"] == "proposed":
            waiting.setdefault(change["parameter"], []).append(
                {key: change[key] for key in ("change_id", "new_value", "effective_from", "proposed_by", "proposed_at")}
            )
    items = [{**_version(row), "pending": waiting.get(row["parameter"], [])} for row in rows]
    return {"items": items}


@operation("parameters.history", "GET", "/parameters/{name}", summary="List each version of one parameter")
def parameter_history(call: Call) -> dict:
    """Result: `{"parameter", "versions": [{"parameter_version_id", "value", "type", "unit", "effective_from",
    "effective_to", "mark", "source", "decision", "approved_by", "approved_at"}], "changes": [{"change_id",
    "new_value", "effective_from", "proposed_by", "proposed_at", "approved_by", "approved_at", "source",
    "status"}], "release": {"bundle_id", "status", "reads"}}`. The release section compares today's selected
    row with the database binding. The versions are oldest first. 404 for an unknown parameter."""
    name = call.path["name"]
    # read model
    rows = call.rt.conn.execute(
        "SELECT * FROM parameter WHERE parameter = ? ORDER BY effective_from", (name,)
    ).fetchall()
    if not rows:
        raise NotFound(f"there is no parameter {name}")
    today = call.rt.clock.today().isoformat()
    selected = call.rt.params.get(name, today)
    version = str(selected[1]) if selected is not None else None
    bundle, status, reads = release_evidence(call.rt.conn, [{"name": name, "as_of": today, "version": version}])
    return {
        "parameter": name,
        "versions": [_version(row) for row in rows],
        "changes": _pending(call, name),
        "release": {"bundle_id": bundle, "status": status, "reads": reads},
    }


@operation(
    "parameters.propose",
    "POST",
    "/parameters/{name}/changes",
    summary="Propose a new value of a parameter (a second administrator must approve it)",
    roles=("administrator",),
    body={"new_value": "Text", "effective_from": "Date", "source": "Text"},
)
def propose_parameter(call: Call) -> dict:
    """Body: `new_value` (text in the form of the type of the parameter), `effective_from` (a date) and `source`
    (the citation or the decision of the institution that supports the value).
    Result: `{"change_id", "status": "proposed"}`. 404 for an unknown parameter. 422 `invalid_fact` for a value
    that does not fit the type or for an empty source."""
    name = call.path["name"]
    try:
        change_id = call.rt.params.propose_change(
            name,
            call.body["new_value"],
            call.body["effective_from"],
            call.user["user_id"],
            source=call.body["source"],
        )
    except FactError as error:
        if error.message.startswith("unknown parameter"):
            raise NotFound(error.message) from None
        raise
    return {"change_id": change_id, "status": "proposed"}


@operation(
    "parameters.approve",
    "POST",
    "/parameter-changes/{change_id}/approve",
    summary="Approve a proposed change of a parameter (another user than the proposer)",
    roles=("administrator",),
)
def approve_parameter(call: Call) -> dict:
    """Result: `{"change_id", "status": "approved", "parameter_version_id"}`. 403 `control` when the approver is
    the proposer (IC-7), or when the change is approved already. 404 for an unknown change."""
    change_id = call.path["change_id"]
    # read model
    found = call.rt.conn.execute("SELECT 1 FROM parameter_change WHERE change_id = ?", (change_id,)).fetchone()
    if found is None:
        raise NotFound(f"there is no change {change_id}")
    version = call.rt.params.approve_change(change_id, call.user["user_id"])
    return {"change_id": change_id, "status": "approved", "parameter_version_id": version}


@operation("parameters.delegations", "GET", "/delegations", summary="List the table of delegated authority")
def list_delegations(call: Call) -> dict:
    """Result: `{"items": [{"delegation_id", "role", "user_id", "max_exposure", "weakest_risk_rating",
    "can_approve_exceptions", "effective_from", "effective_to", "spec_id"}]}`. `max_exposure` is money as text.
    `user_id` is empty for a delegation to a whole role."""
    # read model
    rows = call.rt.conn.execute("SELECT * FROM delegation ORDER BY delegation_id").fetchall()
    items = [{**dict(row), "can_approve_exceptions": bool(row["can_approve_exceptions"])} for row in rows]
    return {"items": items}
