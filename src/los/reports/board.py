"""The board report (control IC-6): the overrides, the exceptions and the compensating controls of a period.

The report reads the records only. Two builds of the same period give the same list.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from los.runtime import Runtime
from los.spec import implements

OVERRIDE = "determination_override"
EXCEPTION = "decision_exception"
COMPENSATING_CONTROL = "compensating_control"


def _day(text: str) -> date:
    return date.fromisoformat(str(text)[:10])


def _in_period(day: date, start: date, end: date) -> bool:
    return start <= day <= end


@implements("IC-6")
def overrides_and_exceptions(rt: Runtime, period_start: date, period_end: date) -> list[dict[str, Any]]:
    """The items of the period, oldest first. Each item has `kind`, `date`, `subject` and `details`.

    - `determination_override`: dated by its request. Include it when the request, approval or refusal is in the period.
      `details` gives the dates and reviewer. A row with no time of request uses the determination.
    - `decision_exception`: one item for each exception of a credit decision, dated by the decision.
    - `compensating_control`: dated by its approval.
    """
    items: list[dict[str, Any]] = []
    overrides = rt.conn.execute(
        "SELECT o.*, d.rule_id, d.subject_id, d.outcome AS original_outcome, d.evaluated_at, "
        "r.refused_by, r.refused_at, r.reason AS refusal_reason "
        "FROM determination_override o JOIN determination d USING (determination_id) "
        "LEFT JOIN determination_override_refusal r ON r.override_id = o.override_id ORDER BY o.override_id"
    ).fetchall()
    for row in overrides:
        day = _day(row["requested_at"] or row["evaluated_at"])
        approved = _day(row["approved_at"]) if row["approved_at"] else None
        refused = _day(row["refused_at"]) if row["refused_at"] else None
        if any(_in_period(item, period_start, period_end) for item in (day, approved, refused) if item):
            items.append(
                {
                    "kind": OVERRIDE,
                    "date": day.isoformat(),
                    "subject": row["subject_id"],
                    "details": {
                        "override_id": row["override_id"],
                        "rule_id": row["rule_id"],
                        "original_outcome": row["original_outcome"],
                        "outcome": row["outcome"],
                        "reason": row["reason"],
                        "requested_by": row["requested_by"],
                        "requested_on": day.isoformat() if row["requested_at"] else None,
                        "approved_by": row["approved_by"],
                        "approved_on": approved.isoformat() if approved else None,
                        "authority": row["authority"],
                        "status": "approved" if row["approved_by"] else "refused" if row["refused_by"] else "pending",
                        "refused_by": row["refused_by"],
                        "refused_at": row["refused_at"],
                        "refusal_reason": row["refusal_reason"],
                    },
                }
            )
    decisions = rt.conn.execute("SELECT id, application_id FROM credit_decision ORDER BY id").fetchall()
    for decision in decisions:
        exceptions = rt.store.get("credit_decision", decision["id"], "exceptions")
        decided = rt.store.get("credit_decision", decision["id"], "decided_at")
        if exceptions is None or decided is None or not isinstance(exceptions.value, list):
            continue
        day = decided.value.date() if hasattr(decided.value, "date") else _day(decided.value)
        if not _in_period(day, period_start, period_end):
            continue
        for number, found in enumerate(exceptions.value, start=1):
            items.append(
                {
                    "kind": EXCEPTION,
                    "date": day.isoformat(),
                    "subject": decision["application_id"],
                    "details": {"decision_id": decision["id"], "number": number, "exception": found},
                }
            )
    controls = rt.conn.execute("SELECT * FROM compensating_control ORDER BY control_id").fetchall()
    for row in controls:
        day = _day(row["approved_at"])
        if _in_period(day, period_start, period_end):
            items.append(
                {
                    "kind": COMPENSATING_CONTROL,
                    "date": day.isoformat(),
                    "subject": row["application_id"],
                    "details": {
                        "control_id": row["control_id"],
                        "duty_pair": row["duty_pair"],
                        "reason": row["reason"],
                        "approved_by": row["approved_by"],
                    },
                }
            )
    return sorted(items, key=lambda item: (item["date"], item["kind"], str(item["details"])))
