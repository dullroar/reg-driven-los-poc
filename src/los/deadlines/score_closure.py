"""Evidence that a specific pricing-notice duty ended without a grant."""

import json
from datetime import datetime

from los.deadlines.ended_duties import Lifecycle, lifecycle
from los.runtime import Runtime
from los.workflow.events import Event, events_of


def _order(event: Event) -> tuple[datetime, int]:
    return event.occurred_at, event.event_id


def denial_includes(rt: Runtime, application_id: str, denial: Event, request_id: str) -> bool:
    """Return whether the denial expressly affects this request or a single historical request proves it."""
    payload = denial.payload
    if "affected_request_ids" in payload:
        scope = payload["affected_request_ids"]
        return isinstance(scope, list) and request_id in scope
    requests = rt.conn.execute(
        "SELECT id, created_at FROM credit_request WHERE application_id = ?", (application_id,)
    ).fetchall()
    return (
        len(requests) == 1
        and requests[0]["id"] == request_id
        and datetime.fromisoformat(requests[0]["created_at"]) <= denial.occurred_at
    )


def _qualifies_fcra(rt: Runtime, application_id: str, party_id: str, event: Event) -> bool:
    details = event.payload
    method = details.get("method")
    if details.get("notice_id") != "N-01" or details.get("received_at") or not isinstance(method, str):
        return False
    if method == "oral":
        return False  # N-01 is the combined written notification on file for this demonstration.
    ids = details.get("communication_ids")
    if not isinstance(ids, list) or not all(isinstance(item, str) and item for item in ids):
        return False
    try:
        send_time = datetime.fromisoformat(details["sent_at"])
        if send_time != event.occurred_at:
            return False
    except (KeyError, TypeError, ValueError):
        return False
    for identifier in ids:
        row = rt.conn.execute(
            "SELECT sent_at, data_snapshot, method FROM communication WHERE application_id = ?"
            " AND communication_id = ? AND template_id = 'N-01' AND recipient_party_id = ?",
            (application_id, identifier, party_id),
        ).fetchone()
        if row is None or row["method"] != method:
            continue
        try:
            if datetime.fromisoformat(row["sent_at"]) != send_time:
                continue
            content = json.loads(row["data_snapshot"]).get("consumer_report")
        except (TypeError, ValueError, AttributeError):
            continue
        if not isinstance(content, dict) or content.get("free_report_days") != 60:
            continue
        reports = content.get("reports")
        if (
            isinstance(reports, list)
            and reports
            and all(
                isinstance(report, dict)
                and all(report.get(key) for key in ("agency_name", "agency_address", "agency_phone"))
                and isinstance(report.get("scores"), list)
                for report in reports
            )
        ):
            return True
    return False


def score_end_evidence(
    rt: Runtime, application_id: str, request_id: str, party_id: str, state: Lifecycle
) -> Event | None:
    """Return a withdrawal or a delivered adverse action notice for this request and consumer."""
    terminal = state.terminal_event
    if terminal is None:
        return None
    if state.terminal == "withdrawn":
        return terminal
    if state.terminal != "denied" or not denial_includes(rt, application_id, terminal, request_id):
        return None
    decision_id = terminal.payload.get("decision_id")
    if not decision_id:
        return None
    return next(
        (
            event
            for event in events_of(rt, application_id, "EV-11")
            if event.event_id > terminal.event_id
            and _order(event) > _order(terminal)
            and event.payload.get("decision_id") == decision_id
            and event.payload.get("decision") == "deny"
            and _qualifies_fcra(rt, application_id, party_id, event)
        ),
        None,
    )


def score_task_ended(rt: Runtime, application_id: str, request_id: str, state: Lifecycle | None = None) -> bool:
    """A request-level AR-18 task ends only when no consumer still needs its determination."""
    from los.deadlines.score_duties import consumers_of

    state = state or lifecycle(rt, application_id)
    if state.terminal == "withdrawn":
        return True
    if state.terminal != "denied":
        return False
    consumers, unresolved = consumers_of(rt, application_id)
    return (
        bool(consumers)
        and not unresolved
        and all(
            score_end_evidence(rt, application_id, request_id, party_id, state) is not None for party_id in consumers
        )
    )
