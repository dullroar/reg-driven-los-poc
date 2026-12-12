"""Determination operations: what the rules decided, why, and the override of a decision (specification 3.9, F-3).

An operation here reads the call and calls one rule function. It holds no rule.
"""

from __future__ import annotations

from typing import Any

from los.db.connection import transaction
from los.operations.registry import Call, NotFound, operation
from los.rules import RULES, determinations
from los.rules.engine import refresh_flood_escrow, run_rules, subjects
from los.rules.flood_escrow_projection import link_escrow
from los.types import UNKNOWN
from los.workflow.tasks import close_resolve_tasks


def _application(call: Call) -> str:
    application_id = call.path["application_id"]
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise NotFound(f"there is no application {application_id}")  # read model
    return application_id


def _determination(call: Call) -> determinations.Determination:
    raw = call.path["determination_id"]
    row = call.rt.conn.execute(  # read model
        "SELECT * FROM determination WHERE determination_id = ?", (int(raw) if raw.isdigit() else -1,)
    ).fetchone()
    if row is None:
        raise NotFound(f"there is no determination {raw}")
    return determinations._from_row(row)


def _override_id(raw: str) -> int:
    digits = raw.lstrip("0") or "0"
    if (
        not raw.isascii()
        or not raw.isdigit()
        or len(digits) > 19
        or (len(digits) == 19 and digits > "9223372036854775807")
    ):
        return -1
    return int(digits)


def _overrides(call: Call, determination_id: int) -> list[dict[str, Any]]:
    rows = call.rt.conn.execute(  # read model
        "SELECT o.*, r.refused_by, r.refused_at, r.reason AS refusal_reason FROM determination_override o "
        "LEFT JOIN determination_override_refusal r ON r.override_id = o.override_id "
        "WHERE o.determination_id = ? ORDER BY o.override_id",
        (determination_id,),
    ).fetchall()
    return [
        {
            "override_id": row["override_id"],
            "outcome": row["outcome"],
            "reason": row["reason"],
            "requested_by": row["requested_by"],
            "requested_at": row["requested_at"],
            "approved_by": row["approved_by"],
            "authority": row["authority"],
            "approved_at": row["approved_at"],
            "approved": row["approved_by"] is not None,
            "status": "approved" if row["approved_by"] is not None else "refused" if row["refused_by"] else "pending",
            "refused_by": row["refused_by"],
            "refused_at": row["refused_at"],
            "refusal_reason": row["refusal_reason"],
        }
        for row in rows
    ]


def _summary(call: Call, item: determinations.Determination) -> dict[str, Any]:
    overrides = _overrides(call, item.determination_id)
    approved = [row for row in overrides if row["approved"]]
    return {
        "determination_id": item.determination_id,
        "rule_id": item.rule_id,
        "rule_version": item.rule_version,
        "subject_entity": item.subject_entity,
        "subject_id": item.subject_id,
        "outcome": item.outcome,
        "effective_outcome": approved[-1]["outcome"] if approved else item.outcome,
        "rationale": item.rationale,
        "cites": list(item.cites),
        "missing_facts": list(item.missing_facts),
        "evaluated_at": item.evaluated_at,
        "override": overrides[-1] if overrides else None,
    }


@operation(
    "determinations.list",
    "GET",
    "/applications/{application_id}/determinations",
    summary="List the current determination of each rule for an application",
)
def list_determinations(call: Call) -> dict:
    """Result: `{"items": [{"determination_id", "rule_id", "rule_version", "subject_entity", "subject_id",
    "outcome", "effective_outcome", "rationale", "cites", "missing_facts", "evaluated_at", "override"}]}`.
    `override` is the newest override record (`override_id`, `outcome`, `reason`, `requested_by`, `approved_by`,
    `authority`, `approved_at`, `approved`, `status`, `requested_at`, `refused_by`, `refused_at`, `refusal_reason`)
    or null. `effective_outcome` is the approved override, else the
    outcome. Sorted by rule and subject. 404 for an unknown application."""
    application_id = _application(call)
    items = []
    for rule_id in sorted(RULES):
        for subject_id in subjects(call.rt, application_id, RULES[rule_id].subject):
            item = determinations.current(call.rt.conn, rule_id, subject_id)
            if item is not None:
                items.append(_summary(call, item))
    return {"items": items}


@operation(
    "determinations.get",
    "GET",
    "/determinations/{determination_id}",
    summary="Show one determination with the facts and parameters that the rule read",
)
def get_determination(call: Call) -> dict:
    """Result: the fields of a list item plus `details`, `facts_read` (`{"entity:id:attribute": value}`),
    `params_read`, `outcomes_read` (the outcomes of the rules that this rule read), `superseded_at`,
    `overrides` (each override record) and `earlier_versions` (the older determinations of the same rule and
    subject, newest first: `determination_id`, `outcome`, `rationale`, `evaluated_at`, `superseded_at`).
    404 for an unknown determination."""
    item = _determination(call)
    older = call.rt.conn.execute(  # read model
        "SELECT determination_id, rule_version, outcome, rationale, evaluated_at, superseded_at FROM determination"
        " WHERE rule_id = ? AND subject_id = ? AND determination_id <> ? ORDER BY determination_id DESC",
        (item.rule_id, item.subject_id, item.determination_id),
    ).fetchall()
    return {
        **_summary(call, item),
        "details": item.details,
        "facts_read": item.facts_read,
        "params_read": item.params_read,
        "outcomes_read": item.outcomes_read,
        "superseded_at": item.superseded_at,
        "overrides": _overrides(call, item.determination_id),
        "earlier_versions": [dict(row) for row in older],
    }


@operation(
    "determinations.run",
    "POST",
    "/applications/{application_id}/determinations/run",
    summary="Evaluate the rules of an application again",
    roles=(
        "loan_officer",
        "customer_service_rep",
        "underwriter",
        "approver",
        "closer",
        "funding_authorizer",
        "funding_releaser",
        "compliance",
        "administrator",
    ),
    body={},
)
def run_determinations(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "changes": [{"rule_id", "subject_id", "old", "new"}]}`. A change
    is a rule result that differs from the stored one. 404 for an unknown application."""
    application_id = _application(call)
    changes = run_rules(call.rt, application_id, by=call.user["user_id"])
    return {
        "ok": True,
        "application_id": application_id,
        "changes": [
            {"rule_id": rule_id, "subject_id": subject_id, "old": old, "new": new}
            for rule_id, subject_id, old, new in changes
        ],
    }


@operation(
    "determinations.request_override",
    "POST",
    "/determinations/{determination_id}/override",
    summary="Ask to override a determination",
    roles=(
        "loan_officer",
        "customer_service_rep",
        "underwriter",
        "approver",
        "closer",
        "funding_authorizer",
        "funding_releaser",
        "compliance",
        "administrator",
    ),
    body={"outcome": "Text", "reason": "Text"},
)
def request_override(call: Call) -> dict:
    """Result: `{"ok": true, "override_id", "determination_id", "approved": false}`. Another user must approve it.
    404 for an unknown determination. 403 `control` for an empty outcome or reason."""
    item = _determination(call)
    override_id = determinations.request_override(
        call.rt.conn,
        item.determination_id,
        call.body["outcome"],
        call.body["reason"],
        call.user["user_id"],
        requested_at=call.rt.clock.now().isoformat(),
    )
    return {"ok": True, "override_id": override_id, "determination_id": item.determination_id, "approved": False}


@operation(
    "determinations.approve_override",
    "POST",
    "/overrides/{override_id}/approve",
    summary="Approve an override as a second user",
    roles=("approver", "compliance"),
    body={"authority": "Text?"},
)
def approve_override(call: Call) -> dict:
    """Result: `{"ok": true, "override_id", "determination_id", "approved": true}`. `authority` names the basis
    of the approval; the default is the roles of the approver. 403 `control` when the approver is the requester
    or the override is approved already. 404 for an unknown override. The approval closes the open task that asks
    to resolve the rule for the subject, unless the effective outcome stays `indeterminate` or the actual
    flood escrow assessment is still unknown."""
    raw = call.path["override_id"]
    authority = call.body.get("authority") or ", ".join(call.user["roles"])
    override_id = _override_id(raw)
    try:
        with transaction(call.rt.conn):
            determination_id = determinations.approve_override(
                call.rt.conn, override_id, call.user["user_id"], authority, call.rt.clock
            )
            _close_task(call, determination_id)
    except determinations.UnknownOverride as error:
        raise NotFound(f"there is no override {raw}") from error
    return {"ok": True, "override_id": override_id, "determination_id": determination_id, "approved": True}


@operation(
    "determinations.refuse_override",
    "POST",
    "/overrides/{override_id}/refuse",
    summary="Refuse an override as a second user",
    roles=("approver", "compliance"),
    body={"reason": "Text"},
)
def refuse_override(call: Call) -> dict:
    """Refuse a pending request with a nonempty `reason` in the body.

    Result: `{"ok": true, "override_id", "determination_id", "approved": false, "status": "refused"}`.
    The rule outcome stays unchanged. 400 for an invalid body, 403 when the role, requester separation,
    reason or request state is invalid, and 404 when the override does not exist.
    """
    raw = call.path["override_id"]
    override_id = _override_id(raw)
    try:
        with transaction(call.rt.conn):
            determination_id = determinations.refuse_override(
                call.rt.conn, override_id, call.user["user_id"], call.body["reason"], call.rt.clock
            )
    except determinations.UnknownOverride as error:
        raise NotFound(f"there is no override {raw}") from error
    return {
        "ok": True,
        "override_id": override_id,
        "determination_id": determination_id,
        "approved": False,
        "status": "refused",
    }


def _close_task(call: Call, determination_id: int) -> None:
    """Close the task of a rule that an approved override decided. An old determination closes nothing."""
    found = call.rt.conn.execute(  # read model
        "SELECT rule_id, subject_id FROM determination WHERE determination_id = ? AND superseded_at IS NULL",
        (determination_id,),
    ).fetchone()
    if found is None:
        return
    if found["rule_id"] == "AR-16":
        scope = call.rt.conn.execute(
            "SELECT credit_request_id, collateral_id FROM collateral_link WHERE id = ?", (found["subject_id"],)
        ).fetchone()
        if scope is not None:
            refresh_flood_escrow(call.rt, found["subject_id"], call.user["user_id"])
            item = determinations.current(call.rt.conn, "AR-16", found["subject_id"])
            actual = link_escrow(item, scope["credit_request_id"], scope["collateral_id"])
            if actual.required == UNKNOWN or actual.unknown_notice:
                return  # Approved credit control is not evidence that a statutory duty has been decided.
    outcome = determinations.effective_outcome(call.rt.conn, found["rule_id"], found["subject_id"])
    if determinations.is_blocking(outcome):
        return
    close_resolve_tasks(
        call.rt,
        found["rule_id"],
        found["subject_id"],
        by=call.user["user_id"],
        reason=f"an override of {found['rule_id']} to {outcome} was approved.",
    )
