"""Match DL-30 delivery evidence to a single persistent duty occurrence."""

from __future__ import annotations

import json
from datetime import datetime

from los.deadlines.score_duties import _COLLATERAL, _PRICING, _REQUEST, _SCORE, ScoreDuty
from los.runtime import Runtime
from los.workflow.events import Event, events_of


def _order(event: Event) -> tuple[datetime, int]:
    return event.occurred_at, event.event_id


def _approval_for(rt: Runtime, application_id: str, request_id: str, event: Event, single: bool) -> bool:
    if event.event_type == "EV-11":
        if event.payload.get("received_at") or event.payload.get("decision") not in ("approve", "approve_reduced"):
            return False
    elif event.event_type != "counteroffer_accepted":
        return False
    explicit = event.payload.get("credit_request_id") or event.payload.get("request_id")
    if explicit is not None:
        return explicit == request_id
    explicit_ids = event.payload.get("approved_request_ids")
    if isinstance(explicit_ids, list):
        return request_id in explicit_ids
    decision_id = event.payload.get("decision_id")
    if decision_id:
        scoped = [
            decision.payload["approved_request_ids"]
            for decision in events_of(rt, application_id, "EV-10")
            if decision.payload.get("decision_id") == decision_id
            and isinstance(decision.payload.get("approved_request_ids"), list)
        ]
        if scoped:
            return len(scoped) == 1 and request_id in scoped[0]
    return single


def _communication(rt: Runtime, application_id: str, duty: ScoreDuty, event: Event) -> str | None:
    payload = event.payload
    ids = payload.get("communication_ids")
    method = payload.get("method")
    if payload.get("notice_id") != duty.notice_id or not isinstance(ids, list) or len(ids) != 1:
        return None
    if not isinstance(ids[0], str) or not ids[0] or not isinstance(method, str):
        return None
    try:
        sent_at = datetime.fromisoformat(payload["sent_at"])
    except (KeyError, TypeError, ValueError):
        return None
    if sent_at.tzinfo is None or sent_at != event.occurred_at:
        return None
    row = rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (ids[0],)).fetchone()
    if row is None:
        return None
    try:
        communication_time = datetime.fromisoformat(row["sent_at"])
    except (TypeError, ValueError):
        return None
    if (row["application_id"], row["template_id"], row["recipient_party_id"], row["method"], row["is_copy"]) != (
        application_id,
        duty.notice_id,
        duty.party_id,
        method,
        0,
    ) or communication_time != sent_at:
        return None
    if duty.notice_id == "N-13" and method == "oral":
        return None
    try:
        snapshot = json.loads(row["data_snapshot"])
    except (TypeError, ValueError):
        return None
    if not isinstance(snapshot, dict):
        return None
    if (snapshot.get("score_notice_route"), snapshot.get("score_notice_basis_id")) != (duty.route, duty.basis_id):
        return None
    if duty.route == "n13_d" and snapshot.get("section_609g_combined") is not True:
        return None
    return ids[0]


def _legacy(rt: Runtime, duty: ScoreDuty, event: Event, registered: list[ScoreDuty], single: bool) -> bool:
    """Recover only a single historic occurrence with unchanged, documented material basis."""
    if not single or len(registered) != 1:
        return False
    outcome = {"N-12": "notice_required", "N-13": "score_disclosure_exception"}.get(duty.notice_id)
    rows = rt.conn.execute(
        "SELECT * FROM determination WHERE rule_id = 'AR-18' AND subject_id = ? ORDER BY determination_id",
        (duty.request_id,),
    ).fetchall()
    historic = [row for row in rows if datetime.fromisoformat(row["evaluated_at"]) <= event.occurred_at]
    current = next((row for row in reversed(rows) if row["superseded_at"] is None), None)
    if not historic or current is None:
        return False
    previous = historic[-1]
    if (
        previous["outcome"] != outcome
        or current["outcome"] != outcome
        or previous["rule_version"] != current["rule_version"]
    ):
        return False
    # Any override makes the historical effective outcome ambiguous.
    if rt.conn.execute(
        "SELECT 1 FROM determination_override WHERE determination_id IN (?, ?) LIMIT 1",
        (previous["determination_id"], current["determination_id"]),
    ).fetchone():
        return False
    links = rt.conn.execute(
        "SELECT id, party_id, created_at FROM application_party WHERE application_id = ?", (event.application_id,)
    ).fetchall()
    for link in links:
        if datetime.fromisoformat(link["created_at"]) > event.occurred_at:
            return False
        for entity, entity_id, attribute in (
            ("application_party", link["id"], "role"),
            ("party", link["party_id"], "party_kind"),
        ):
            facts = rt.conn.execute(
                "SELECT collected_at, superseded_at FROM fact WHERE entity = ? AND entity_id = ? AND attribute = ?",
                (entity, entity_id, attribute),
            ).fetchall()
            if any(
                fact["superseded_at"] is not None or datetime.fromisoformat(fact["collected_at"]) > event.occurred_at
                for fact in facts
            ):
                return False
    # A newly attached collateral or new pricing row changes the structural basis too.
    for table in ("pricing_terms", "collateral_link"):
        for row in rt.conn.execute(
            f"SELECT created_at FROM {table} WHERE credit_request_id = ?", (duty.request_id,)
        ).fetchall():
            if datetime.fromisoformat(row["created_at"]) > event.occurred_at:
                return False
    for entity, query, attributes in (
        ("credit_request", "SELECT id FROM credit_request WHERE id = ?", _REQUEST),
        ("pricing_terms", "SELECT id FROM pricing_terms WHERE credit_request_id = ?", (*_PRICING, "rate_set_date")),
        ("collateral", "SELECT collateral_id AS id FROM collateral_link WHERE credit_request_id = ?", _COLLATERAL),
        (
            "credit_score",
            "SELECT DISTINCT value AS id FROM fact WHERE entity = 'pricing_terms'"
            " AND attribute = 'used_credit_score_id'"
            " AND entity_id IN (SELECT id FROM pricing_terms WHERE credit_request_id = ?)",
            _SCORE,
        ),
    ):
        for item in rt.conn.execute(query, (duty.request_id,)).fetchall():
            for attribute in attributes:
                facts = rt.conn.execute(
                    "SELECT collected_at, superseded_at FROM fact WHERE entity = ? AND entity_id = ? AND attribute = ?",
                    (entity, item["id"], attribute),
                ).fetchall()
                if any(
                    f["superseded_at"] is not None or datetime.fromisoformat(f["collected_at"]) > event.occurred_at
                    for f in facts
                ):
                    return False
    # A determination's read set must itself have existed at the send and remain current.
    try:
        reads = json.loads(previous["facts_read"])
        for fact_id in reads.values():
            if not str(fact_id).isdigit():
                continue
            fact = rt.conn.execute(
                "SELECT collected_at, superseded_at FROM fact WHERE fact_id = ?", (int(fact_id),)
            ).fetchone()
            if (
                fact is None
                or fact["superseded_at"] is not None
                or datetime.fromisoformat(fact["collected_at"]) > event.occurred_at
            ):
                return False
    except (TypeError, ValueError, AttributeError):
        return False
    return True


def matching_stop(rt: Runtime, application_id: str, duty: ScoreDuty, registered: list[ScoreDuty]) -> Event | None:
    """Return the first valid delivery for this occurrence, leaving ambiguous evidence unmatched."""
    requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,)).fetchall()
    single = len(requests) == 1 and requests[0]["id"] == duty.request_id
    events = events_of(rt, application_id)
    approvals = [e for e in events if _approval_for(rt, application_id, duty.request_id, e, single)]
    closing = [e for e in events if e.event_type == "EV-16"]
    for event in events:
        if event.event_type != "risk_based_pricing_notice_sent":
            continue
        payload = event.payload
        communication_id = _communication(rt, application_id, duty, event)
        if communication_id is None or duty.route == "review" or type(duty.basis_id) is not int:
            continue
        if (payload.get("score_notice_route"), payload.get("score_notice_basis_id")) != (duty.route, duty.basis_id):
            continue
        if payload.get("credit_request_id") != duty.request_id or payload.get("score_duty_id") != duty.trigger.event_id:
            continue
        if event.event_id <= duty.trigger.event_id or _order(event) < _order(duty.trigger):
            continue
        if duty.route in {"n12_score", "n12_no_score"}:
            if not any(_order(approval) <= _order(event) for approval in approvals):
                continue
            if any(_order(event) >= _order(close) for close in closing):
                continue
        elif duty.route in {"n13_d", "n13_f"}:
            if any(event.occurred_at > close.occurred_at for close in closing):
                continue
            if duty.route == "n13_f":
                basis_events = [item for item in events if item.event_id == duty.basis_id]
                if len(basis_events) != 1:
                    continue
                evidence = basis_events[0].payload.get("evidence", {})
                try:
                    requested = datetime.fromisoformat(evidence["score_requested_at"])
                    responded = datetime.fromisoformat(evidence["agency_responded_at"])
                    reviewed_at = evidence.get("promptness_reviewed_for")
                    reviewed = datetime.fromisoformat(reviewed_at) if reviewed_at else None
                    prompt = event.occurred_at == responded or (
                        evidence.get("promptness_reviewed") is True and reviewed == event.occurred_at
                    )
                    if event.occurred_at < requested or event.occurred_at < responded or not prompt:
                        continue
                except (KeyError, TypeError, ValueError):
                    continue
        else:
            continue
        if any(
            other.event_id < event.event_id
            and other.event_type == "risk_based_pricing_notice_sent"
            and communication_id in other.payload.get("communication_ids", [])
            and other.payload.get("score_duty_id") != duty.trigger.event_id
            for other in events
            if isinstance(other.payload.get("communication_ids", []), list)
        ):
            continue
        return event
    return None
