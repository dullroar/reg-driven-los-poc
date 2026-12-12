"""FIG term cells with an explicit boundary on the evidence available today.

The request's generic current attributes are not tied to a proposed or executed
version. An executed term-set rate is usable only when its version is unique.
See Regulation C sections 1003.4(a)(21), (22), (25), and (27).
"""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.reports.hmda_register_evidence import Evidence
from los.workflow.events import events_of


def approved_rate_cell(rt, application_id, request_id, action_date, evidence=None):
    """Read a term version written by the request's approval decision."""
    if not isinstance(action_date, str):
        return None
    zone = ZoneInfo(INSTITUTION_ZONE)
    try:
        as_of = date.fromisoformat(action_date)
    except ValueError:
        return None
    decisions = [
        event
        for event in events_of(rt, application_id, "EV-10")
        if event.payload.get("state") == "approved"
        and isinstance(event.payload.get("approved_request_ids"), list)
        and request_id in event.payload["approved_request_ids"]
        and event.occurred_at.astimezone(zone).date() <= as_of
        and event.recorded_at <= rt.clock.now()
    ]
    if not decisions:
        return None
    latest = max(event.occurred_at for event in decisions)
    matches = [event for event in decisions if event.occurred_at == latest]
    if len(matches) != 1:
        return None
    (decision,) = matches
    rows = rt.conn.execute(
        "SELECT term_set_id, rate, recorded_at FROM term_set"
        " WHERE credit_request_id = ? AND stage = 'approved' AND recorded_by = ?",
        (request_id, decision.recorded_by),
    )
    try:
        versions = [
            row
            for row in rows
            if decision.occurred_at <= datetime.fromisoformat(row["recorded_at"]) <= decision.recorded_at
        ]
        if len(versions) != 1:
            return None
        (version,) = versions
        rate = Decimal(str(version["rate"]))
        if not rate.is_finite() or rate < 0:
            return None
    except (InvalidOperation, TypeError, ValueError):
        return None
    if evidence is not None:
        evidence.add("fig:78", "record", decision.event_id, name="approval_event")
        evidence.add("fig:78", "record", version["term_set_id"], name="term_set")
    return [format(rate, "f"), ""]


def term_cells(
    rt: Any, credit_request_id: str, action: str, fact_value: Any, *, evidence: Evidence | None = None
) -> dict[str, list[str]]:
    """Return FIG field number -> [text, missing reason] for term evidence."""
    del fact_value  # The unversioned request facts do not establish the required term stage.
    gap = "The applicable proposed or legal-obligation term version is not established."
    cells = {str(number): ["", gap] for number in (78, 79, 82, 84, 85, 86)}
    if evidence is not None:
        for number in cells:
            evidence.include(f"fig:{number}", "action_taken")
    if action == "6":
        cells["79"] = ["NA", ""]  # Purchased covered loans: section 1003.4(a)(22).
    if action == "1":
        rows = rt.conn.execute(
            "SELECT term_set_id, rate FROM term_set WHERE credit_request_id = ? AND stage = 'executed'",
            (credit_request_id,),
        ).fetchall()
        if evidence is not None:
            for source in rows:
                evidence.add("fig:78", "record", source["term_set_id"], name="term_set")
        if len(rows) == 1:
            try:
                rate = Decimal(str(rows[0]["rate"]))
                if rate.is_finite() and rate >= 0:
                    cells["78"] = [format(rate, "f"), ""]
            except (InvalidOperation, ValueError):
                pass
    if evidence is not None:
        for number, (_, reason) in cells.items():
            if reason:
                evidence.add(f"fig:{number}", "missing", "applicable_term_version")
    return cells
