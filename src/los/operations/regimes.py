"""Regime operations: the compliance marks of one application and of all applications (decision D-5).

An operation here reads the call and calls one report function. It holds no rule.
"""

from __future__ import annotations

from typing import Any

from los.operations.registry import BadRequest, Call, NotFound, operation
from los.reports import regimes
from los.workflow.states import status_of

PROBLEM_MARKS = (regimes.OUT_OF_COMPLIANCE, regimes.ATTENTION)
APPLICANT_ROLES = ("borrower", "applicant")


def _regime(item: regimes.Regime) -> dict[str, Any]:
    return {
        "regime_id": item.regime_id,
        "label": item.label,
        "short_label": item.short_label,
        "regulator": item.regulator,
        "citation": item.citation,
    }


def _facts(call: Call, entity: str, entity_id: str) -> dict[str, Any]:
    return {name: fact.value for name, fact in call.rt.store.current(entity, entity_id).items()}


def _principal_applicant(call: Call, application_id: str, facts: dict[str, Any]) -> str | None:
    party_id = facts.get("notice_recipient_party_id")
    if not party_id:
        for link in call.rt.conn.execute(  # read model
            "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
        ).fetchall():
            if _facts(call, "application_party", link["id"]).get("role") in APPLICANT_ROLES:
                party_id = link["party_id"]
                break
    return _facts(call, "party", party_id).get("legal_name") if party_id else None


def _user(call: Call, user_id: str | None) -> dict[str, Any] | None:
    if not user_id:
        return None
    row = call.rt.conn.execute(  # read model
        "SELECT display_name FROM app_user WHERE user_id = ?", (user_id,)
    ).fetchone()
    return {"user_id": user_id, "display_name": row["display_name"] if row else user_id}


def _row(call: Call, application_id: str, facts: dict[str, Any]) -> dict[str, Any]:
    # An application with no number or no assigned officer gives null for it.
    return {
        "application_id": application_id,
        "application_number": facts.get("application_number"),
        "principal_applicant": _principal_applicant(call, application_id, facts),
        "status": status_of(call.rt, application_id),
        "assigned_officer": _user(call, facts.get("assigned_officer_user_id")),
    }


@operation(
    "regimes.status",
    "GET",
    "/applications/{application_id}/regimes",
    summary="Show the compliance mark of each regime of an application, with the reasons",
)
def regime_status(call: Call) -> dict:
    """Result: `{"application_id", "application_number", "principal_applicant", "status", "assigned_officer":
    {"user_id", "display_name"} or null, "regimes": [{"regime_id", "label", "short_label", "regulator",
    "citation", "mark", "reasons": [{"mark", "rule", "subject_entity", "subject_id", "subject", "text",
    "citation"}]}]}`. `mark` is `out_of_compliance`, `attention`, `in_compliance` or `not_applicable`. `rule` is a
    rule ID or a deadline ID. The regimes are in the order of `regimes.csv`. The operation changes nothing.
    `suite_directory` adds the current 18-domain projection and the separate auditor.
    404 for an unknown application."""
    application_id = call.path["application_id"]
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise NotFound(f"there is no application {application_id}")  # read model
    known = regimes.load_regimes(call.rt.reference_dir)
    found = regimes.regime_statuses(call.rt, application_id, known)
    return {
        **_row(call, application_id, _facts(call, "application", application_id)),
        "regimes": [
            {**_regime(regime), "mark": status.mark, "reasons": status.reasons}
            for regime, status in zip(known, found, strict=True)
        ],
        "suite_directory": regimes.suite_directory(call.rt, application_id, known, found),
    }


@operation(
    "regimes.dashboard",
    "GET",
    "/regimes/dashboard",
    summary="Show the compliance marks of each application",
)
def regime_dashboard(call: Call) -> dict:
    """Result: `{"regimes": [{"regime_id", "label", "short_label", "regulator", "citation"}], "items":
    [{"application_id", "application_number", "principal_applicant", "status", "assigned_officer", "marks":
    {regime_id: mark}}], "counts": {regime_id: {mark: count}}}`, with the items sorted by `application_id`.

    Query, each optional: `status` and `assigned_to` (a user ID of the assigned loan officer, or `me`) keep those
    applications. `regime` keeps one regime in `regimes`, `marks` and `counts`. `only=problems` keeps the items
    with an `out_of_compliance` or `attention` mark. `counts` counts the applications before `only` applies.
    400 for an unknown `regime` or `only`."""
    only = call.query.get("only")
    if only and only != "problems":
        raise BadRequest("the value of `only` is `problems`", {"only": "unknown value"})
    known = regimes.load_regimes(call.rt.reference_dir)
    shown = known
    wanted_regime = call.query.get("regime")
    if wanted_regime:
        shown = [item for item in known if item.regime_id == wanted_regime]
        if not shown:
            raise BadRequest(f"there is no regime {wanted_regime}", {"regime": "unknown value"})
    wanted_status = call.query.get("status")
    wanted_user = call.query.get("assigned_to")
    if wanted_user == "me":
        wanted_user = call.user["user_id"]
    counts = {item.regime_id: dict.fromkeys(regimes.MARKS, 0) for item in shown}
    items = []
    for found in call.rt.conn.execute("SELECT id FROM application ORDER BY rowid").fetchall():  # read model
        application_id = found["id"]
        facts = _facts(call, "application", application_id)
        if wanted_status and status_of(call.rt, application_id) != wanted_status:
            continue
        if wanted_user and facts.get("assigned_officer_user_id") != wanted_user:
            continue
        statuses = regimes.regime_statuses(call.rt, application_id, shown)
        for status in statuses:
            counts[status.regime_id][status.mark] += 1
        if only and not any(status.mark in PROBLEM_MARKS for status in statuses):
            continue
        marks = {status.regime_id: status.mark for status in statuses}
        items.append({**_row(call, application_id, facts), "marks": marks})
    return {"regimes": [_regime(item) for item in shown], "items": items, "counts": counts}
