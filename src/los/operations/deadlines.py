"""Deadline operations: the legal clocks of an application, apart from the internal warnings (specification 6.2).

DL-R1: an internal warning (class O) is not a legal deadline (class M). The two classes are two lists.
"""

from __future__ import annotations

from typing import Any

import los.deadlines.conditions  # noqa: F401 - registers the condition functions
import los.deadlines.notice_clocks  # noqa: F401
import los.deadlines.trid  # noqa: F401
from los.deadlines.conditions import PLAIN_EVENTS, PREDICATES, WAIVER_EVENT, condition_status
from los.deadlines.engine import Deadline, DeadlineRule, deadlines_of, earliest_consummation_date, load_rules
from los.operations.registry import Call, NotFound, operation

LEGAL = "M"
WARNING = "O"
NOT_BEFORE = "not_before"
CONDITION = "condition"


def _row(item: Deadline, rule: DeadlineRule | None, trigger_type: str) -> dict[str, Any]:
    return {
        "deadline_id": item.deadline_id,
        "deadline_rule_id": item.deadline_rule_id,
        "title": rule.title if rule else "",
        "due_at": item.due_at.isoformat() if item.due_at else None,
        "status": item.status,
        "class": item.cls,
        "method": rule.method if rule else "",
        "trigger_event_id": item.trigger_event_id,
        "trigger_event": trigger_type,
        "satisfied_by_event_id": item.satisfied_by_event_id,
        "subject_id": item.subject_id,
        "calendar": rule.calendar if rule else "",
        "citation": rule.cite if rule else "",
        "note": item.note,
    }


def _condition_rows(rules: list[DeadlineRule]) -> dict[str, DeadlineRule]:
    """The first rule row of each condition deadline, except the dated settlement provider list duty."""
    found: dict[str, DeadlineRule] = {}
    for rule in rules:
        base = rule.spec_id.split(" ")[0]
        # b03-deadlines-final-status: DL-03 stays in legal deadlines; it is not a closing condition.
        if base == "DL-03":
            continue
        if rule.method == CONDITION or base in PREDICATES:
            found.setdefault(base, rule)
    return found


@operation(
    "deadlines.list",
    "GET",
    "/applications/{application_id}/deadlines",
    summary="List the legal deadlines, the internal warnings and the conditions of an application",
)
def list_deadlines(call: Call) -> dict:
    """Result: `{"legal": [row], "internal_warnings": [row], "earliest_consummation": {"date", "rows": [row]},
    "conditions": [{"deadline_rule_id", "title", "citation", "state", "reason"}], "condition_events":
    [{"condition", "label"}] (the values that `deadlines.record_condition` accepts)}`. A row has `deadline_id`,
    `deadline_rule_id`, `title`, `due_at` (a date or null), `status`, `class`, `method`, `trigger_event_id`,
    `trigger_event`, `satisfied_by_event_id`, `subject_id`, `calendar`, `citation` and `note`. `legal` has only
    class M rows and `internal_warnings` has only class O rows (DL-R1). `earliest_consummation.date` is null
    when no waiting row exists. `state` of a condition is `not_applicable`, `not_determined` (no determination,
    or an `indeterminate` one; a gate blocks it as it blocks `open`), `open`, `met` or `waived`. `reason` is one
    sentence that says why, with the rule ID. 404 for an unknown application."""
    application_id = call.path["application_id"]
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise NotFound(f"there is no application {application_id}")  # read model
    rules = load_rules(call.rt.reference_dir)
    by_id = {rule.spec_id: rule for rule in rules}
    event_types = {
        r["event_id"]: r["event_type"]
        for r in call.rt.conn.execute(
            "SELECT event_id, event_type FROM event WHERE application_id = ?", (application_id,)
        )
    }
    rows = [
        _row(item, by_id.get(item.deadline_rule_id), event_types.get(item.trigger_event_id, ""))
        for item in deadlines_of(call.rt, application_id)
    ]
    earliest = earliest_consummation_date(call.rt, application_id)
    giving = [
        row
        for row in rows
        if earliest is not None
        and row["class"] == LEGAL
        and row["method"] == NOT_BEFORE
        and row["status"] in ("open", "met")
        and row["due_at"] == earliest.isoformat()
    ]
    conditions = []
    for base, rule in sorted(_condition_rows(rules).items()):
        status = condition_status(call.rt, application_id, base)
        conditions.append(
            {
                "deadline_rule_id": base,
                "title": rule.title,
                "citation": rule.cite,
                "state": status.state,
                "reason": status.reason,
            }
        )
    return {
        "legal": [row for row in rows if row["class"] == LEGAL],
        "internal_warnings": [row for row in rows if row["class"] == WARNING],
        "earliest_consummation": {"date": earliest.isoformat() if earliest else None, "rows": giving},
        "conditions": conditions,
        "condition_events": [
            {"condition": name, "label": text} for name, text in PLAIN_EVENTS.items() if name != WAIVER_EVENT
        ],
    }
